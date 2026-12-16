#!/bin/bash
# Authorize Windows SSH public key in Ubuntu VM
mkdir -p ~/.ssh
cat /mnt/bdtdataset/id_ed25519.pub >> ~/.ssh/authorized_keys
sort -u ~/.ssh/authorized_keys -o ~/.ssh/authorized_keys
chmod 600 ~/.ssh/authorized_keys
chmod 700 ~/.ssh
echo "=== SSH Key Successfully Authorized for varshithar306 ==="