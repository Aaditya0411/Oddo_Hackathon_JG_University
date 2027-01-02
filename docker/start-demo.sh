#!/bin/bash
# Starts Odoo 18.0 with the PashuMitra stack, installing modules on first boot.
set -e
cd "$(dirname "$0")"

installed=/var/lib/odoo/pashumitra_installed

if [ ! -e ../oca/calendar/resource_booking ]; then
    echo "OCA submodules are missing. Run: git submodule update --init --recursive --depth 1" >&2
    exit 1
fi

if [ ! -e "$installed" ]; then
    echo "Installing PashuMitra modules (first run takes a few minutes)..."
    export PGHOST="$HOST" PGUSER="$USER" PGPASSWORD="$PASSWORD"
    dropdb --if-exists --force pashumitra
    bash odoo.sh \
        --init=pet_care_management,pet_care_portal,pashumitra_core,pashumitra_pharmacy,pashumitra_boarding,pashumitra_clinical,pashumitra_billing \
        --stop-after-init
    if [ "$(psql --dbname=pashumitra --tuples-only --no-align --command="
        SELECT bool_and(demo) FROM ir_module_module
        WHERE name IN (
            'pet_care_management',
            'pashumitra_core',
            'pashumitra_pharmacy',
            'pashumitra_boarding',
            'pashumitra_clinical',
            'pashumitra_billing'
        )
        ")" != t ]; then
        echo "Warning: demo data did not fully load. Check logs above." >&2
    fi
    touch "$installed"
fi

echo "Starting PashuMitra at http://localhost:${ODOO_PORT:-8069}"
exec bash odoo.sh --no-database-list
