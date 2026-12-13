import hashlib

data = "Hello"

hash_value = hashlib.sha256(data.encode())

print(hash_value.hexdigest())