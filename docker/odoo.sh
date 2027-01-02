#!/bin/bash
# Runs Odoo 18.0 for PashuMitra with all required addons paths.
repo=/mnt/pashumitra
exec /entrypoint.sh odoo \
    --database=pashumitra \
    --addons-path="$repo,$repo/oca/partner-contact,$repo/oca/calendar,$repo/oca/sale-workflow,$repo/oca/web" \
    --http-port="${ODOO_PORT:-8069}" \
    "$@"
