FROM python:3.11.2-slim-buster

# Install necessary packages
RUN apt-get update && apt-get install -y \
    libmagic-dev 
    # wget \
    # gnupg2

# # Add PostgreSQL APT repository
# RUN echo "deb http://apt.postgresql.org/pub/repos/apt/ bullseye-pgdg main" > /etc/apt/sources.list.d/pgdg.list \
#     && wget --quiet -O - https://www.postgresql.org/media/keys/ACCC4CF8.asc | apt-key add -

# # Install PostgreSQL client
# RUN apt-get update && apt-get install -y \
#     postgresql-client-16

RUN mkdir -p /usr/src/app
WORKDIR /usr/src/app

ENV PYTHONUNBUFFERED 1

COPY . .

# Install gcc and Python dependencies
RUN apt-get update \
  && apt-get -y install gcc \
  && apt-get clean \
  && pip install --upgrade pip \
  && pip install -r requirements/stage.txt

ENTRYPOINT ["/usr/src/app/entrypoint.sh"]
