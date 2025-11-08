

## Git Process

This is a single-person project (Professor Coleman).  Therefore,
I don't need a fancy git process, and I will push and pull
directly to the main repo.


## Dev Setup

* Create a virtual environment

  ```
  python3 -m venv .venv
  ```

* Install the required packages

  ```
  source .venv/bin/activiate
  pip install -r requirements.txt
  ```

* Create a `.env` file:

  ```
  DOMAIN_SUFFIX=moraviancs.click
  ```

## Database Setup

The system uses sqlite as its database.  To create the DB and insert sample data:

* Create the database tables:

  ```
  sqlite3 dns.db < create_tables.sql
  ```

* Add sample data:

  ```
  sqlite3 dns.db < add_data.sql
  ```


## Local Deploy

* Make sure the virtual environment is active

  ```
  source .venv/bin/activate
  ```

* Launch the web server in debug mode

  ```
  python app.py
  ```
  
