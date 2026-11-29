// SPDX-License-Identifier: MIT
pragma solidity ^0.8.29;

import {ISystemContract} from "@reactive/src/interfaces/ISystemContract.sol";
import {AbstractReactive} from "@reactive/src/base/AbstractReactive.sol";

/// @notice Experimental Omni price-guard callback requester. Not deployed.
contract PriceGuardReactive is AbstractReactive {
    uint64 internal constant CALLBACK_GAS_LIMIT = 1000000;
    address public immutable owner;
    uint256 private immutable originChainId;
    address private immutable originContract;
    uint256 private immutable topic0;
    uint256 public destinationChainId;
    address public recipient;
    mapping(bytes32 => bool) public requested;

    error OnlyOwner();
    error InvalidDestination();
    event DestinationSet(uint256 chainId, address recipient);
    event CallbackRequested(bytes32 indexed eventId, uint256 indexed txHash, uint256 logIndex);

    constructor(uint256 originChainId_, address originContract_, uint256 topic0_) payable {
        require(originChainId_ != 0 && originContract_ != address(0) && topic0_ != 0, "invalid origin");
        owner = msg.sender;
        originChainId = originChainId_;
        originContract = originContract_;
        topic0 = topic0_;
        SYSTEM.subscribe(originChainId_, originContract_, topic0_, REACTIVE_IGNORE, REACTIVE_IGNORE, REACTIVE_IGNORE);
    }

    function setDestination(uint256 destinationChainId_, address recipient_) external {
        if (msg.sender != owner) revert OnlyOwner();
        if (destinationChainId_ == 0 || recipient_ == address(0)) revert InvalidDestination();
        destinationChainId = destinationChainId_;
        recipient = recipient_;
        emit DestinationSet(destinationChainId_, recipient_);
    }

    function react(LogRecord calldata log_) external override onlySystem {
        if (log_.chainId != originChainId || log_.contractAddress != originContract || log_.topic0 != topic0
            || log_.opCode != 2 || log_.data.length != 64 || log_.blockHash == 0 || log_.txHash == 0) return;
        (uint256 referenceCents, uint256 observedCents) = abi.decode(log_.data, (uint256, uint256));
        if (observedCents <= referenceCents || recipient == address(0)) return;

        // Omni supplies the canonical block hash, transaction hash and log index.
        bytes32 eventId = keccak256(abi.encode(log_.chainId, log_.blockHash, log_.txHash, log_.logIndex));
        if (requested[eventId]) return;
        requested[eventId] = true;
        bytes memory payload = abi.encodeWithSignature(
            "onPriceGuard(address,bytes32,bytes32,uint256,uint256)",
            address(0), eventId, bytes32(log_.topic1), referenceCents, observedCents
        );
        SYSTEM.requestCallbackV_1_0(ISystemContract.CallbackConfiguration_V_1_0({
            chainId: destinationChainId, recipient: recipient, gasLimit: CALLBACK_GAS_LIMIT, payload: payload
        }));
        emit CallbackRequested(eventId, log_.txHash, log_.logIndex);
    }
}
