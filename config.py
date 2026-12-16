
# Currency information
COIN_NAME = "E-Coin"
COIN_SYMBOL = "EC"
COIN = 100_000_000

# Block configuration
BLOCK_VERSION = 1
HEADER_SIZE = 80
ZERO_HASH = "00" * 32

# Mining configuration
INITIAL_BITS = 0x1F00FFFF
MAX_NONCE = 2**32 - 1
BLOCK_INTERVAL = 30
DIFFICULTY_INTERVAL = 20

# Monetary policy
INITIAL_REWARD = 50 * COIN
HALVING_INTERVAL = 1000
COINBASE_MATURITY = 5

# Genesis block configuration
GENESIS_TIMESTAMP = 1797206400
GENESIS_MESSAGE = "E-Coin: The beginning of our network"

GENESIS_NONCE = 37557

GENESIS_HASH = (
    "0000f3747f9423af96cfc0964df47b1ff"
    "dd706dcf1c9a8e10f31bcefe67ac149"
)

# Difficulty adjustment policy
RETARGET_FACTOR = 4
MAX_FUTURE_SECONDS = 120
