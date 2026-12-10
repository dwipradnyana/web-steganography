import argparse
import io
import os
import random
import sys

from PIL import Image, ImageOps

from B import ZAGZIG
from jpeg_decoder import jpegDecoder
from jpeg_encoder import jpegEncoder


class MessageTooLong(ValueError):
    """The image has too few usable coefficients; `capacity` is how many bytes fit."""

    def __init__(self, capacity):
        super().__init__(f'Message too long: only about {capacity} bytes fit in this image')
        self.capacity = capacity


class Encoder:
    """Writes a JPEG of `image` to `out` with a message (bytes) embedded in it."""

    def __init__(self, image, quality, out):
        self.out = out
        # The output has no EXIF data, so the rotation must be applied to the pixels.
        image = ImageOps.exif_transpose(image)
        if image.has_transparency_data:
            image = image.convert('RGBA')
            image = Image.alpha_composite(Image.new('RGBA', image.size, 'white'), image)
        self.image = image.convert('RGB')
        self.jpeg_encoder = jpegEncoder(self.image, quality, out, None)
        self.cover_coeff = self.jpeg_encoder.coeff

    def write(self, data):
        self.data = data
        self.stego_coeff = self.cover_coeff.tolist()
        self.embedData_f3()
        self.write_coeff(self.stego_coeff, self.out)

    def write_cover(self, out):
        """Write the same JPEG without a message, to measure the embedding alone."""
        self.write_coeff(self.cover_coeff, out)

    def write_coeff(self, coeff, out):
        self.jpeg_encoder.coeff = coeff
        self.jpeg_encoder.out = out
        self.jpeg_encoder.writeHeads()
        self.jpeg_encoder.writeImage()

    def capacity(self):
        """Estimate how many message bytes fit, after `write`.

        A +-1 coefficient becomes 0 when it has to carry a 0 bit, and then carries
        nothing, so the capacity depends on the message. The unused coefficients
        are therefore filled with random bits.
        """
        rng = random.Random(0)
        bits, bit = 0, rng.getrandbits(1)
        cover = self.cover_coeff.tolist()
        for i in range(self.last_index+1, len(cover)):
            value = abs(cover[i])
            if i%64==0 or value==0 or (value==1 and bit==0): continue
            bits += 1
            bit = rng.getrandbits(1)
        return len(self.data) + bits//8

    def embedData_f3(self):
        coeff=self.stego_coeff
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
                    byte_embed=self.data[data_index]
                    data_index+=1
                    need_embed=8
                bit_embed=byte_embed&1
                byte_embed>>=1
                need_embed-=1
        else:
            # The loop only breaks once every bit is embedded.
            raise MessageTooLong(max(data_index-1,0))
        self.last_index=i


class Decoder:
    """Writes the message (bytes) found in the JPEG `data` to `out`."""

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
                self.out.write(bytes([byte_extract]))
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
        with open(args.datafile, 'rb') as file_:
            data = file_.read()
        output = io.BytesIO()
        try:
            Encoder(Image.open(args.image), args.quality, output).write(data)
        except MessageTooLong as error:
            sys.exit(str(error))
        with open(args.output or 'stego.jpg', 'wb') as file_:
            file_.write(output.getvalue())
    elif method in ('decode', 'd'):
        with open(args.image, 'rb') as image:
            output = io.BytesIO()
            Decoder(image.read(), output).read()
        if args.output:
            with open(args.output, 'wb') as file_:
                file_.write(output.getvalue())
        else:
            sys.stdout.buffer.write(output.getvalue() + b'\n')
    else:
        parser.error('METHOD must be "ENCODE" or "DECODE"')


if __name__ == '__main__':
    main()

# python jsteg_f3.py encode -i image.jpeg -f abc.txt -o output.jpeg
# python jsteg_f3.py decode -i output.jpeg
