import json
import os
from dotenv import load_dotenv
from web3 import Web3
from web3.middleware import geth_poa_middleware
from solcx import compile_standard, install_solc

# Load environment variables
load_dotenv()

PRIVATE_KEY = os.getenv("PRIVATE_KEY")
MY_ADDRESS = os.getenv("MY_ADDRESS")
RPC_URL = os.getenv("RPC_URL")
CHAIN_ID = int(os.getenv("CHAIN_ID"))

# Read Solidity file
with open("SimpleStorage.sol", "r") as file:
    simple_storage_file = file.read()

print("Installing Solidity compiler...")
install_solc("0.6.0")

# Compile contract
compiled_sol = compile_standard(
    {
        "language": "Solidity",
        "sources": {
            "SimpleStorage.sol": {
                "content": simple_storage_file
            }
        },
        "settings": {
            "outputSelection": {
                "*": {
                    "*": ["abi", "metadata", "evm.bytecode"]
                }
            }
        },
    },
    solc_version="0.6.0",
)

# Save compiled code
with open("compiled_code.json", "w") as file:
    json.dump(compiled_sol, file)

# Get ABI & Bytecode
bytecode = compiled_sol["contracts"]["SimpleStorage.sol"]["SimpleStorage"]["evm"]["bytecode"]["object"]
abi = json.loads(
    compiled_sol["contracts"]["SimpleStorage.sol"]["SimpleStorage"]["metadata"]
)["output"]["abi"]

# Connect to blockchain
w3 = Web3(Web3.HTTPProvider(RPC_URL))
w3.middleware_onion.inject(geth_poa_middleware, layer=0)

if not w3.is_connected():
    raise Exception("Web3 not connected")

print("Connected to blockchain")

# Contract object
SimpleStorage = w3.eth.contract(abi=abi, bytecode=bytecode)
nonce = w3.eth.get_transaction_count(MY_ADDRESS)

# Build deployment transaction
transaction = SimpleStorage.constructor().build_transaction({
    "chainId": CHAIN_ID,
    "from": MY_ADDRESS,
    "nonce": nonce,
    "gasPrice": w3.eth.gas_price,
})

# Sign & send
signed_txn = w3.eth.account.sign_transaction(transaction, PRIVATE_KEY)
tx_hash = w3.eth.send_raw_transaction(signed_txn.rawTransaction)

print("Deploying contract...")
tx_receipt = w3.eth.wait_for_transaction_receipt(tx_hash)

print("Contract deployed at:", tx_receipt.contractAddress)

# Interact with contract
simple_storage = w3.eth.contract(
    address=tx_receipt.contractAddress,
    abi=abi
)

# Read value
print("Initial Stored Value:", simple_storage.functions.retrieve().call())

# Store new value
store_txn = simple_storage.functions.store(15).build_transaction({
    "chainId": CHAIN_ID,
    "from": MY_ADDRESS,
    "nonce": nonce + 1,
    "gasPrice": w3.eth.gas_price,
})

signed_store_txn = w3.eth.account.sign_transaction(store_txn, PRIVATE_KEY)
tx_store_hash = w3.eth.send_raw_transaction(signed_store_txn.rawTransaction)
w3.eth.wait_for_transaction_receipt(tx_store_hash)

print("Updated Stored Value:", simple_storage.functions.retrieve().call())
