class Block:
    # (Exercise 5)
    def zigzag(self, matrix):
        length = len(matrix)

        new = []
        n = 0

        while n <= length - 1:
            i = n
            j = 0

            temp = []

            while i >= 0 and j <= length - 1:
                temp.append(matrix[i][j])

                i -= 1
                j += 1

            new.append(temp)

            n += 1

        k = 1

        while k <= length - 1:
            i = length - 1
            j = k

            temp = []

            while i >= 0 and j <= length - 1:
                temp.append(matrix[i][j])

                i -= 1
                j += 1

            new.append(temp)

            k += 1

        for diagonal in range(len(new)):
            if diagonal % 2 == 1:
                new[diagonal].reverse()

        result = []

        for diagonal in new:
            for value in diagonal:
                result.append(value)

        return result

    def inverse_zigzag(self, new):
        length = 8      # Because we know it will be an 8x8 matrix

        matrix = []

        for i in range(length):
            row = []

            for j in range(length):
                row.append(0)

            matrix.append(row)

        diagonals = []

        n = 0

        while n <= length - 1:
            i = n
            j = 0

            temp = []

            while i >= 0 and j <= length - 1:
                temp.append((i, j))

                i -= 1
                j += 1

            diagonals.append(temp)

            n += 1

        k = 1

        while k <= length - 1:
            i = length - 1
            j = k

            temp = []

            while i >= 0 and j <= length - 1:
                temp.append((i, j))

                i -= 1
                j += 1

            diagonals.append(temp)

            k += 1


        for diagonal in range(len(diagonals)):
            if diagonal % 2 == 1:
                diagonals[diagonal].reverse()

        index = 0

        for diagonal in diagonals:
            for i, j in diagonal:
                matrix[i][j] = new[index]
                index += 1

        return matrix