
## AWS_Cross_DNS

The AWS Academy Learner Lab does not allow students to
use Route53 (DNS).  As a result, students must refer
to resources using the long EC2 names.

Moravian University owns `moraviancs.click`, and
this web app gives students the ability to register
the IP address of an EC2 instance as a subdomain.

A student `coleman` in the course `298` could be
given `coleman298.moraviancs.click`.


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


## Local Deploy

* Make sure the virtual environment is active

  ```
  source .venv/bin/activate
  ```

* Launch the web server in debug mode

  ```
  python app.py
  ```
  
