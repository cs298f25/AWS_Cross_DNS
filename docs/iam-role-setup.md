# IAM Setup for Route53 Access

This document explains how to set up IAM credentials with minimal Route53 permissions for this application.

## Required Route53 Permissions

The application needs the following Route53 permissions:

1. **`route53:ListHostedZonesByName`** - To look up the hosted zone ID during initialization
2. **`route53:ChangeResourceRecordSets`** - To create, update, and delete DNS A records for student subdomains (used in rebuild step 4)

## IAM Policy

Create an IAM policy with the following JSON:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "route53:ListHostedZonesByName"
      ],
      "Resource": "*"
    },
    {
      "Effect": "Allow",
      "Action": [
        "route53:ChangeResourceRecordSets"
      ],
      "Resource": "arn:aws:route53:::hostedzone/*"
    }
  ]
}
```

**Note:** You can further restrict the `ChangeResourceRecordSets` permission to a specific hosted zone by replacing `*` with your actual hosted zone ID:
```json
"Resource": "arn:aws:route53:::hostedzone/YOUR_HOSTED_ZONE_ID"
```

## Creating IAM Credentials

### Option 1: IAM User (Recommended for On-Prem Servers)

For on-premises servers, create an IAM user:

1. Go to AWS IAM Console → Users → Create User
2. Name the user (e.g., `dns-subdomain-manager`)
3. Attach the policy created above (or create a user policy with the same permissions)
4. Create Access Keys:
   - Go to the user → Security credentials tab
   - Click "Create access key"
   - Choose "Application running outside AWS" or "Command Line Interface (CLI)"
   - Save the Access Key ID and Secret Access Key securely

5. Configure credentials on your server using one of these methods:

   **Method A: .env File (Recommended for this application)**
   
   Since this application uses `python-dotenv`, you can add credentials to your `.env` file:
   ```bash
   DOMAIN_SUFFIX=moraviancs.click
   AWS_ACCESS_KEY_ID=your_access_key_id
   AWS_SECRET_ACCESS_KEY=your_secret_access_key
   ```
   
   **Note:** Environment variables (including those loaded from `.env`) take precedence over the AWS credentials file. This means if you have credentials in both `.env` and `~/.aws/credentials`, boto3 will use the ones from `.env`.

   **Method B: AWS Credentials File**
   ```bash
   mkdir -p ~/.aws
   cat > ~/.aws/credentials << EOF
   [default]
   aws_access_key_id = YOUR_ACCESS_KEY_ID
   aws_secret_access_key = YOUR_SECRET_ACCESS_KEY
   EOF
   chmod 600 ~/.aws/credentials
   ```

   **Method C: Environment Variables (System-wide)**
   ```bash
   export AWS_ACCESS_KEY_ID=your_access_key_id
   export AWS_SECRET_ACCESS_KEY=your_secret_access_key
   ```

### Option 2: IAM Role (For EC2/ECS/Lambda Only)

If your application runs on EC2, ECS, or Lambda:

1. Go to AWS IAM Console → Roles → Create Role
2. Select "AWS service" → "EC2" (or "ECS task" or "Lambda")
3. Attach the policy created above
4. Name the role (e.g., `DNSSubdomainManagerRole`)
5. Attach the role to your EC2 instance, ECS task, or Lambda function

The application will automatically use the role's credentials - **no additional configuration needed**.

