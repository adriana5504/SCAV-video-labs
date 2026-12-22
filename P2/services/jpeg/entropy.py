class RunLengthEncoding:
    # (Exercise 7) Run-Length Encoding (RLE): https://en.wikipedia.org/wiki/Run-length_encoding
    def rle_encode(self, data):
        if not data:
            return []

        encoded = []
        count = 1
        current = data[0]

        for value in data[1:]:
            if value == current:
                count += 1
            else:
                encoded.append((count, int(current)))
                current = value
                count = 1

        #Add the last run
        encoded.append((count, int(current)))
        return encoded

    # Decode RLE data back to the original sequence
    def rle_decode(self, encoded_data):
        decoded = []
        for count, value in encoded_data:
            decoded.extend([value] * count)
        return decoded