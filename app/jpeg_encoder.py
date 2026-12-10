import math

import numpy as np

from B import *


def create(value=None, *args):
    if len(args) and args[0]:
        return [create(value,*args[1:]) for i in range(round(args[0]))]
    else: return value

def forward_dct(values):
    """One AAN DCT pass (scaled) over a list of 8 arrays."""
    s07,s16,s25,s34=(values[j]+values[7-j] for j in range(4))
    d07,d16,d25,d34=(values[j]-values[7-j] for j in range(4))
    t10,t11,t12,t13=s07+s34,s16+s25,s16-s25,s07-s34
    z1=(t12+t13)*0.707106781
    even=[t10+t11,t13+z1,t10-t11,t13-z1]
    t10,t11,t12=d34+d25,d25+d16,d16+d07
    z5=(t10-t12)*0.382683433
    z2=0.541196100*t10+z5
    z4=1.306562965*t12+z5
    z3=t11*0.707106781
    z11,z13=d07+z3,d07-z3
    return [even[0],z11+z4,even[1],z13-z2,even[2],z13+z2,even[3],z11-z4]

class jpegEncoder(object):
    comp_num=3
    hsamp_factor=[2,1,1]
    vsamp_factor=[2,1,1]
    qtable_number=[0,1,1]
    dctable_number=[0,1,1]
    actable_number=[0,1,1]
    def __init__(self,image,quality,out,comment):
        self.image=image
        self.image_width,self.image_height=image.size
        self.quality=quality
        self.out=out
        self.comment=comment
        self.getYcc()
        self.initDct()
        self.initHuff()
        self.getCoeff()
    def getYcc(self):
        rgb=np.asarray(self.image,dtype=np.float64)
        r,g,b=rgb[:,:,0],rgb[:,:,1],rgb[:,:,2]
        Y=0.299*r+0.587*g+0.114*b
        Cb=-0.16874*r-0.33126*g+0.5*b+128
        Cr=0.5*r-0.41869*g-0.08131*b+128
        # The MCU grid is rounded up; pixels past the edge repeat the last one.
        self.mcu_rows=math.ceil(self.image_height/16)
        self.mcu_cols=math.ceil(self.image_width/16)
        rows=np.minimum(np.arange(self.mcu_rows*16),self.image_height-1)
        cols=np.minimum(np.arange(self.mcu_cols*16),self.image_width-1)
        half_rows=2*np.minimum(np.arange(self.mcu_rows*8),max(self.image_height//2-1,0))
        half_cols=2*np.minimum(np.arange(self.mcu_cols*8),max(self.image_width//2-1,0))
        self.comp=[Y[np.ix_(rows,cols)],Cb[np.ix_(half_rows,half_cols)],Cr[np.ix_(half_rows,half_cols)]]

    def initDct(self):
        self.quantum=create(0,2,64)
        self.divisors=create(0,2,64)
        quality=min(max(self.quality,1),100)
        if quality<50: quality=5000/quality
        else: quality=200-quality*2
        for i in range(2):
            self.quantum[i]=[]
            for q in QUANTUM[i]:
                p=int((q*quality+50)/100)
                if p<=0: self.quantum[i].append(1)
                elif p>255: self.quantum[i].append(255)
                else: self.quantum[i].append(p)
            self.divisors[i]=[]
            for j in range(len(self.quantum[i])):
                self.divisors[i].append(8*AAN[j%8]*AAN[j//8]*self.quantum[i][j])

    def initHuff(self):
        self.dc=create(0,2,12,2)
        self.ac=create(0,2,255,2)
        def cal(bits,val,matrix):
            p=0
            code=0
            for l in range(1,17):
                for i in range(bits[l]):
                    matrix[val[p]]=[code,l]
                    p+=1
                    code+=1
                code<<=1
        for i in range(2):
            cal(BITS[i<<1],VAL[i<<1],self.dc[i])
            cal(BITS[i<<1|1],VAL[i<<1|1],self.ac[i])

    def getCoeff(self):
        self.coeff=np.empty((self.mcu_rows*self.mcu_cols,6,64),dtype=np.int32)
        block=0
        for comp in range(self.comp_num):
            v,h=self.vsamp_factor[comp],self.hsamp_factor[comp]
            # Axes: MCU row, block row, y, MCU column, block column, x
            blocks=self.comp[comp].reshape(self.mcu_rows,v,8,self.mcu_cols,h,8)-128
            values=forward_dct([blocks[...,x] for x in range(8)])
            values=np.stack(values,axis=-1)
            values=forward_dct([values[:,:,y] for y in range(8)])
            values=np.stack(values,axis=-2)
            # Now: MCU row, block row, MCU column, block column, y, x
            values=values.transpose(0,2,1,3,4,5).reshape(-1,v*h,64)
            values=np.rint(values/np.array(self.divisors[self.qtable_number[comp]]))
            self.coeff[:,block:block+v*h]=values
            block+=v*h
        self.coeff=self.coeff.ravel()

    def write_array(self,data):
        length=((data[2]&0xff)<<8)+(data[3]&0xff)+2
        self.out.write(bytearray(data[:length]))

    def writeHeads(self):
        SOI=[0xff,0xd8]
        self.out.write(bytearray(SOI))

        APP=[0xff, 0xe0, 0x00, 0x10, 0x4a, 0x46,
             0x49, 0x46, 0x00, 0x01, 0x01, 0x01,
             0x00, 0x60, 0x00, 0x60, 0x00, 0x00]
        self.write_array(APP)

        comment=self.comment
        if comment:
            length=len(comment)+2
            COM=[0xff,0xfe,length>>8&0xff,length&0xff]
            comment=[ord(i) for i in comment]
            COM.extend(comment)
            self.write_array(COM)

        DQT=[0xff,0xdb,0x00,0x84]
        for k in range(2):
            DQT.append(k)
            DQT.extend([self.quantum[k][ZIGZAG[i]] for i in range(64)])
        self.write_array(DQT)

        SOF=[0xff,0xc0,0x00,0x11,0x08,
             self.image_height>>8&0xff,self.image_height&0xff,
             self.image_width>>8&0xff,self.image_width&0xff,
             self.comp_num]
        for i in range(self.comp_num):
            SOF.append(i+1)
            SOF.append(self.hsamp_factor[i]<<4|self.vsamp_factor[i])
            SOF.append(self.qtable_number[i])
        self.write_array(SOF)

        DHT=[0xff,0xc4,0,0]
        for i in range(4):
            DHT.extend(BITS[i])
            DHT.extend(VAL[i])
        DHT[2]=len(DHT)-2>>8&0xff
        DHT[3]=len(DHT)-2&0xff
        self.write_array(DHT)

        SOS=[0xff,0xda,0x00,0x0c,self.comp_num]
        for i in range(self.comp_num):
            SOS.append(i+1)
            SOS.append(self.dctable_number[i]<<4|self.actable_number[i])
        SOS.extend([0x00,0x3f,0x00])
        self.write_array(SOS)

    def writeImage(self):
        """Huffman-encode `self.coeff`, all blocks at once."""
        zigzag=np.asarray(self.coeff).reshape(-1,64)[:,ZIGZAG]
        count=len(zigzag)
        comp=np.tile([0,0,0,0,1,2],count//6)
        table=np.minimum(comp,1)
        dc_code,dc_size=np.array(self.dc).transpose(2,0,1)
        ac_code,ac_size=np.array(self.ac).transpose(2,0,1)

        # Every symbol has a code, a size in bits, and a key that gives its place.
        # Place 0 of a block is the DC value, 1-63 the AC values, 64 the end marker.
        codes,sizes,keys=[],[],[]
        def add(code,size,block,place,before=0):
            codes.append(code)
            sizes.append(size)
            keys.append((block*65+place)*2+1-before)
        def add_values(value,code,size,bits,block,place):
            # Negative values are stored as value-1, in the lowest `bits` bits.
            low=np.where(value<0,value-1,value)&((1<<bits)-1)
            add(code<<bits|low,size+bits,block,place)

        dc=zigzag[:,0].astype(np.int64)
        for c in range(self.comp_num):
            blocks=np.flatnonzero(comp==c)
            dc[blocks]=np.diff(dc[blocks],prepend=0)
        bits=np.frexp(np.abs(dc))[1].astype(np.int64)
        blocks=np.arange(count)
        add_values(dc,dc_code[table,bits],dc_size[table,bits],bits,blocks,0)

        block,place=np.nonzero(zigzag[:,1:])
        place+=1
        value=zigzag[block,place].astype(np.int64)
        first=np.diff(block,prepend=-1)!=0
        run=place-np.where(first,0,np.roll(place,1))-1
        bits=np.frexp(np.abs(value))[1].astype(np.int64)
        symbol=(run%16)<<4|bits
        add_values(value,ac_code[table[block],symbol],ac_size[table[block],symbol],bits,block,place)

        # A run of 16 zeros has its own symbol.
        long_block,long_place=np.repeat(block,run//16),np.repeat(place,run//16)
        long_table=table[long_block]
        add(ac_code[long_table,0xf0],ac_size[long_table,0xf0],long_block,long_place,before=1)

        ended=blocks[zigzag[:,63]==0]
        add(ac_code[table[ended],0],ac_size[table[ended],0],ended,64)

        order=np.argsort(np.concatenate(keys),kind='stable')
        codes=np.concatenate(codes)[order]
        sizes=np.concatenate(sizes)[order]
        stream=[]
        for i in range(0,len(codes),1<<20):  # in parts, to limit the memory use
            code,size=codes[i:i+(1<<20)],sizes[i:i+(1<<20)]
            shift=np.repeat(np.cumsum(size),size)-np.arange(size.sum())-1
            stream.append((np.repeat(code,size)>>shift&1).astype(np.uint8))
        data=np.packbits(np.concatenate(stream)).tobytes()
        self.out.write(data.replace(b'\xff',b'\xff\x00'))

        EOI=[0xff,0xd9]
        self.out.write(bytearray(EOI))
