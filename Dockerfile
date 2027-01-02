# PashuMitra - Odoo 18.0 Community Image
FROM odoo:18.0 AS odoo
USER root
COPY requirements.txt /tmp/requirements.txt
RUN pip3 install --break-system-packages --no-cache-dir -r /tmp/requirements.txt
USER odoo

FROM odoo AS test
USER root
RUN curl --fail --silent --show-error --location --output /tmp/chrome.deb \
        https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb \
    && apt-get update \
    && apt-get install --yes --no-install-recommends /tmp/chrome.deb python3-websocket \
    && rm -rf /tmp/chrome.deb /var/lib/apt/lists/*
USER odoo

FROM odoo
