from base import UrlEncoder

class Base62UrlEncoder(UrlEncoder):
    ALPHABET = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"

    def encode(self, key: int) -> str:
        if key == 0:
            return self.ALPHABET[0]
        
        base = len(self.ALPHABET)
        encoded_str = ""

        while key > 0:
            rem = key % base
            encoded_str = self.ALPHABET[rem] + encoded_str
            key = key // base

        return encoded_str