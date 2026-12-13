# Ubuntu practice machine for the Linux challenges.
# "tree" is left out on purpose: installing it is one of the challenges.
FROM ubuntu:24.04
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
      sudo nano less curl ca-certificates iproute2 iputils-ping procps cron file bash-completion \
 && rm -rf /var/lib/apt/lists/*
RUN useradd -m -s /bin/bash learner \
 && echo "learner ALL=(ALL) NOPASSWD:ALL" > /etc/sudoers.d/learner \
 && chmod 440 /etc/sudoers.d/learner \
 && touch /home/learner/.sudo_as_admin_successful
USER learner
WORKDIR /home/learner
ENV TERM=xterm-256color
CMD ["bash", "-l"]
