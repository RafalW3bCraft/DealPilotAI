# Merchant Catalog Starter Kit

Organize authentic products and manually delivered services before entering them
into a store. This package contains editable CSV and Markdown templates, not
inventory, supplier stock, a managed store or a purchase authorization.

1. Complete PRODUCT_WORKSHEET.md for each item you are authorized to offer.
2. Fill catalog-import.csv with your actual data. Keep a backup of the blank file.
3. Read PUBLISHING_CHECKLIST.md before previewing the CSV in your store workspace.
4. Preview every row; resolve errors and SKU/version conflicts before import.
5. Publish only reviewed offerings through your authenticated merchant workspace.

Required CSV fields match DealPilotAI's catalog parser. For a new item use version1;
use explicit true/false for publication and availability. Drafts should use false.
Physical items require real stock. Services use offering_type=service, documented
scope/delivery terms and an explicit accepting_orders choice; their stock is0.
Currency must use three uppercase letters and price must be positive.

Live prices and stock remain server-owned. Editing this file does not update the
live store. Existing inventory must be adjusted through its audited stock workflow.
No account setup, automatic import, product sourcing or fulfillment is included.

These templates are also available in the public DealPilotAI source repository.
A proposed commercial offering is for a convenient packaged copy and agreed manual
delivery, not exclusive software. Retain the included LICENSE when redistributing.
