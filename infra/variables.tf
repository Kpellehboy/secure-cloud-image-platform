
variable "aws_region" {
  description = "AWS region for infrastructure deployment"
  type        = string
  default     = "us-east-1"
}

variable "s3_bucket_name" {
  description = "Existing S3 bucket used by Secure Cloud Image Platform"
  type        = string

  default = "secure-cloud-image-platform-826028392728-0e5e8878"
}
