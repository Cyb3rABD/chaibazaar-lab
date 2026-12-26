# ChaiBazaar practice lab - VULNERABLE BY DESIGN. Localhost only.
FROM python:3.12-slim

# A low-privilege user that the web app runs as. After the web foothold
# (file-upload -> command execution) you land here, as "chaiapp".
RUN useradd -m -s /bin/bash chaiapp

# MISTAKE #6 (password reuse): the server's root password is the SAME string
# that is sitting in plaintext in the app's db.conf. In real breaches this one
# habit - one password everywhere - is what turns a small foothold into root.
RUN echo 'root:Ch@iBazaar_DB_2026' | chpasswd

WORKDIR /opt/chaibazaar
COPY app/ /opt/chaibazaar/app/

# Put the flags where they realistically live, with realistic permissions:
#  - the user flag is readable once you have the web foothold (chaiapp)
#  - the root flag is readable ONLY by root (so you must escalate first)
RUN mv /opt/chaibazaar/app/data/flags/user_flag.txt /home/chaiapp/user_flag.txt \
 && chown chaiapp:chaiapp /home/chaiapp/user_flag.txt && chmod 644 /home/chaiapp/user_flag.txt \
 && mv /opt/chaibazaar/app/data/flags/root_flag.txt /root/root_flag.txt \
 && chown root:root /root/root_flag.txt && chmod 600 /root/root_flag.txt \
 && rmdir /opt/chaibazaar/app/data/flags 2>/dev/null || true \
 && mkdir -p /opt/chaibazaar/app/data/uploads \
 && chown -R chaiapp:chaiapp /opt/chaibazaar/app/data

EXPOSE 8080
USER chaiapp
ENV CHAI_HOST=0.0.0.0 CHAI_PORT=8080
CMD ["python", "/opt/chaibazaar/app/server.py"]
