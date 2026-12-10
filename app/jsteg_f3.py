import argparse
import io
import os
import sys

from PIL import Image

from B import ZAGZIG
from jpeg_decoder import jpegDecoder
from jpeg_encoder import jpegEncoder


class Encoder:
    def __init__(self, image, quality, out):
        self.out = out
        self.jpeg_encoder = jpegEncoder(image, quality, out, 'by: Jatin Mandav')

    def write(self, data):
        self.data = data
        self.jpeg_encoder.writeHeads()

        self.embedData_f3()
        self.jpeg_encoder.writeImage()

    def embedData_f3(self):
        coeff=self.jpeg_encoder.coeff
        byte_embed=len(self.data)
        if byte_embed>0x7fffffff: byte_embed=0x7fffffff
        bit_embed=byte_embed&1
        byte_embed>>=1
        need_embed=31
        data_index=0
        for i,j in enumerate(coeff):
            if i%64==0 or j==0: continue
            if j>0 and (j&1)!=bit_embed: coeff[i]-=1
            elif j<0 and (j&1)!=bit_embed: coeff[i]+=1
            if coeff[i]!=0:
                if need_embed==0:
                    if data_index>=len(self.data): break
                    byte_embed=ord(self.data[data_index])
                    data_index+=1
                    need_embed=8
                bit_embed=byte_embed&1
                byte_embed>>=1
                need_embed-=1

class Decoder:
    def __init__(self, data, out):
        self.out = out
        self.data = data
        self.jpeg_decoder = jpegDecoder(data)

    def read(self):
        self.jpeg_decoder.readHeads()
        self.jpeg_decoder.readImage()

        self.extractData_f3()

    def extractData_f3(self):
        coeff=self.jpeg_decoder.coeff
        i,pos=0,-1
        finish,length=0,0
        need_extract=0
        byte_extract=0
        while i<32:
            pos+=1
            j=pos-pos%64+ZAGZIG[pos%64]
            if j%64==0 or coeff[j]==0: continue
            if coeff[j]&1: length|=1<<i
            i+=1

        while finish<length:
            pos+=1
            j=pos-pos%64+ZAGZIG[pos%64]
            if j%64==0 or coeff[j]==0: continue
            if coeff[j]&1: byte_extract|=1<<need_extract
            need_extract+=1
            if need_extract==8:
                self.out.write(chr(byte_extract&0xff))
                need_extract=0
                byte_extract=0
                finish+=1


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('METHOD', help='"ENCODE" or "DECODE"')
    parser.add_argument('-i', '--image', required=True, help='Input Image')
    parser.add_argument('-f', '--datafile', help='Input Data File to Encode')
    parser.add_argument('-o', '--output', help='Path to Output File')
    parser.add_argument('-q', '--quality', type=int, default=80, help='Quality of JPG image')
    args = parser.parse_args()

    if not os.path.exists(args.image):
        sys.exit('Image not Found!')

    method = args.METHOD.lower()
    if method in ('encode', 'e'):
        if not args.datafile or not os.path.exists(args.datafile):
            sys.exit('Data File not Found!')
        with open(args.datafile, 'r') as file_:
            data = file_.read()
        with open(args.output or 'stego.jpg', 'wb') as output:
            Encoder(Image.open(args.image), args.quality, output).write(data)
    elif method in ('decode', 'd'):
        with open(args.image, 'rb') as image:
            output = io.StringIO()
            Decoder(image.read(), output).read()
        if args.output:
            with open(args.output, 'w') as file_:
                file_.write(output.getvalue())
        else:
            print(output.getvalue())
    else:
        parser.error('METHOD must be "ENCODE" or "DECODE"')


if __name__ == '__main__':
    main()

# python jsteg_f3.py encode -i image.jpeg -f abc.txt -o output.jpeg
# python jsteg_f3.py decode -i output.jpeg
