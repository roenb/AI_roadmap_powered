FROM caddy:2

# Copy the Caddyfile into the image
COPY Caddyfile /etc/caddy/Caddyfile

# Run Caddy with our config and *no file watching*
CMD ["caddy", "run", "--config", "/etc/caddy/Caddyfile", "--watch=false"]