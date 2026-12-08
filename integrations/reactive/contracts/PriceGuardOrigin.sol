// SPDX-License-Identifier: MIT
pragma solidity ^0.8.29;

/// @notice Origin event for a catalog price guard.
/// @dev Emitted prices are publisher signals, not merchant price authority.
contract PriceGuardOrigin {
    address public immutable publisher;
    uint256 public constant COOLDOWN_SECONDS = 60;
    mapping(bytes32 => uint256) public lastPublishedAt;

    error UnauthorizedPublisher();
    error InvalidSignal();
    error PublisherCooldown();

    event PriceGuardTripped(bytes32 indexed sku, uint256 referenceCents, uint256 observedCents);

    constructor() {
        publisher = msg.sender;
    }

    function trip(bytes32 sku, uint256 referenceCents, uint256 observedCents) external {
        if (msg.sender != publisher) revert UnauthorizedPublisher();
        if (sku == bytes32(0) || observedCents <= referenceCents) revert InvalidSignal();
        uint256 previous = lastPublishedAt[sku];
        if (previous != 0 && block.timestamp < previous + COOLDOWN_SECONDS) revert PublisherCooldown();
        lastPublishedAt[sku] = block.timestamp;
        emit PriceGuardTripped(sku, referenceCents, observedCents);
    }
}
