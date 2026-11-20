// SPDX-License-Identifier: MIT
pragma solidity ^0.8.29;

import {IPayable} from "@reactive/src/interfaces/IPayable.sol";
import {AbstractCallback} from "@reactive/src/base/AbstractCallback.sol";

/// @notice Experimental authenticated destination. Not deployed.
contract PriceGuardCallback is AbstractCallback {
    mapping(bytes32 => bool) public handled;
    event Handled(bytes32 indexed eventId, address indexed reactive, bytes32 indexed sku,
        uint256 referenceCents, uint256 observedCents);

    constructor(IPayable callbackProxy_, address callbackSender_)
        payable AbstractCallback(callbackProxy_, callbackSender_) {
        require(address(callbackProxy_) != address(0) && callbackSender_ != address(0), "invalid sender");
    }

    function onPriceGuard(address reactive_, bytes32 eventId, bytes32 sku, uint256 referenceCents, uint256 observedCents)
        external onlyServiceProvider onlyCallbackSender(reactive_)
    {
        if (handled[eventId]) return;
        handled[eventId] = true;
        emit Handled(eventId, reactive_, sku, referenceCents, observedCents);
    }
}
