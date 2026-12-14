
from block import Block


class Blockchain:

    def __init__(self):

        self.chain = []

        self.create_genesis_block()


    def create_genesis_block(self):

        genesis = Block(
            0,
            "00" * 32,
            "Genesis Block"
        )

        self.chain.append(genesis)


    def get_latest_block(self):

        return self.chain[-1]


    def add_block(self, data):

        previous_block = self.get_latest_block()

        new_block = Block(
            previous_block.index + 1,
            previous_block.hash,
            data
        )

        self.chain.append(new_block)

        return new_block


    def is_valid(self):

        if len(self.chain) == 0:
            return False

        expected_genesis = Block(
            0,
            "00" * 32,
            "Genesis Block"
        )

        try:

            genesis = self.chain[0]

            if genesis.index != expected_genesis.index:
                return False

            if genesis.previous_hash != expected_genesis.previous_hash:
                return False

            if genesis.data != expected_genesis.data:
                return False

            if genesis.hash != expected_genesis.hash:
                return False

            for i in range(len(self.chain)):

                current_block = self.chain[i]

                if current_block.index != i:
                    return False

                if current_block.hash != current_block.calculate_hash():
                    return False

                if i > 0:

                    previous_block = self.chain[i - 1]

                    if current_block.previous_hash != previous_block.hash:
                        return False

        except (ValueError, TypeError, OverflowError, AttributeError):

            return False

        return True


    def display(self):

        for block in self.chain:

            block.display()

            print("-" * 60)


if __name__ == "__main__":

    blockchain = Blockchain()

    blockchain.add_block("Ehsan sends 5 coins to Ali")

    blockchain.add_block("Ali sends 2 coins to Reza")

    blockchain.display()

    print("Blockchain valid:", blockchain.is_valid())
