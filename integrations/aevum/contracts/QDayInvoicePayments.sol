// SPDX-License-Identifier: MIT
pragma solidity 0.8.39;

import {IERC20} from "@openzeppelin/contracts/token/ERC20/IERC20.sol";
import {SafeERC20} from "@openzeppelin/contracts/token/ERC20/utils/SafeERC20.sol";
import {ReentrancyGuard} from "@openzeppelin/contracts/utils/ReentrancyGuard.sol";

/// @notice Experimental Aevum-only invoice protocol. Not a deployed address.
/// No keys, administrator, upgrade mechanism, custody or withdrawal function.
contract QDayInvoicePayments is ReentrancyGuard {
    using SafeERC20 for IERC20;

    uint256 public constant CHAIN_ID = 44005;
    IERC20 public constant TOKEN = IERC20(0x456569838f1d43009A91ebA4263147Afd7233483);
    bytes32 public constant DOMAIN = sha256("DealPilotAI/QDay/invoice/v1");
    mapping(bytes32 => bool) public paid;

    event InvoicePaid(
        bytes32 indexed commitment, bytes32 indexed nonce, address indexed payer,
        address merchant, uint256 amount, uint256 deadline
    );

    constructor() {
        require(block.chainid == CHAIN_ID, "Aevum Testnet only");
        require(address(TOKEN).code.length != 0, "Token unavailable");
    }

    function invoiceKey(bytes32 nonce, address payer, address merchant, uint256 amount, uint256 deadline)
        public view returns (bytes32)
    {
        return sha256(abi.encode(DOMAIN, CHAIN_ID, address(this), address(TOKEN),
            nonce, payer, merchant, amount, deadline));
    }

    /// @notice Buyer must separately approve only the exact amount to this contract.
    /// A receipt is useful only when matched to an immutable server-owned invoice.
    function pay(bytes32 nonce, address merchant, uint256 amount, uint256 deadline)
        external nonReentrant
    {
        require(block.chainid == CHAIN_ID, "Aevum Testnet only");
        require(nonce != bytes32(0) && amount > 0, "Invalid invoice");
        require(merchant != address(0) && merchant != msg.sender && merchant != address(this), "Invalid recipient");
        require(block.timestamp <= deadline, "Invoice expired");
        bytes32 commitment = invoiceKey(nonce, msg.sender, merchant, amount, deadline);
        require(!paid[commitment], "Already paid");
        paid[commitment] = true;
        uint256 payerBefore = TOKEN.balanceOf(msg.sender);
        uint256 merchantBefore = TOKEN.balanceOf(merchant);
        TOKEN.safeTransferFrom(msg.sender, merchant, amount);
        require(payerBefore - TOKEN.balanceOf(msg.sender) == amount, "Incorrect debit");
        require(TOKEN.balanceOf(merchant) - merchantBefore == amount, "Incorrect credit");
        emit InvoicePaid(commitment, nonce, msg.sender, merchant, amount, deadline);
    }
}
