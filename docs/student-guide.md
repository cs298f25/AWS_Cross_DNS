
## Overview

The AWS Learner Lab environment does not allow students to utilize the features of Route
53, the service that provides DNS.  As a result, all applications must use the
IP address or auto-generated domain name that AWS provides.  This makes many applications
more cumbersome to develop, and features like HTTPS are difficult to use.

I created a system called [`AWS_Cross_DNS` repo](https://github.com/cs298f25/AWS_Cross_DNS)
that allows students to register the IP address of an EC2 instance
with subdomain of the department-owned `moraviancs.click` top-level domain (TLD).  
You will run a script on your EC2 instance that will register the IP of the machine
with a subdomain such as `colemanbweb.moraviancs.click`.

The webpage [https://webapps.cs.moravian.edu/awsdns/](https://webapps.cs.moravian.edu/awsdns/)
is a simple dashboard that shows the subdomains and associated IP addresses that each
student has register.


## Setup

In the [`cs298f25/AWS_Cross_DNS` repo](https://github.com/cs298f25/AWS_Cross_DNS) you will find the script file [`register_ip.sh`](https://raw.githubusercontent.com/cs298f25/AWS_Cross_DNS/refs/heads/main/register_ip.sh).  To set up the script:

* Create a file named `register_ip.sh` in the root of your project
* Copy the [`register_ip.sh`](https://raw.githubusercontent.com/cs298f25/AWS_Cross_DNS/refs/heads/main/register_ip.sh) script into your newly created file
* In a terminal window, add execute permissions to the file

   ```
   chmod +x register_ip.sh
   ```

* Add and commit the file to your repo


## Deploy Process


1. Create an EC2 instance (make sure HTTP and/or HTTPS ports are available)
2. SSH to your instance
3. Clone your repo
4. In your repo folder create a `.env` file containing:

  ```
  USERNAME=yourusername
  LABEL=web
  TOKEN=your-bearer-token-here
  ```
 
 NOTE 1:  Your username and bearer token are used for authentication and must match
   the values I provided.

 NOTE 2: **NEVER commit your `.env` file to your repo.**

5. Run the `register_ip.sh` script

  ```
  ./register_ip.sh
  ```

  The output will be something like:

  ```
  Retrieving public IP address...
  Public IP: 98.93.29.151
  Registering subdomain: colemanbweb...
  SUCCESS: Subdomain colemanbweb registered with IP 98.93.29.151
  ```

  You can see what subdomains are registered on the [`AWS_Cross_DNS`](https://webapps.cs.moravian.edu/awsdns/) webpage.

6. Deploy your application


