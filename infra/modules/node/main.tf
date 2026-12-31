variable "public_key" { type = string }
variable "admin_cidr" { type = string }
data "aws_ami" "ubuntu" {
  most_recent = true
  owners      = ["099720109477"]
  filter {
    name   = "name"
    values = ["ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-*"]
  }
}
resource "aws_vpc" "atlas" {
  cidr_block           = "10.80.0.0/16"
  enable_dns_hostnames = true
}
resource "aws_subnet" "node" {
  vpc_id     = aws_vpc.atlas.id
  cidr_block = "10.80.1.0/24"
}
resource "aws_internet_gateway" "gw" { vpc_id = aws_vpc.atlas.id }
resource "aws_route" "public" {
  route_table_id         = aws_vpc.atlas.main_route_table_id
  destination_cidr_block = "0.0.0.0/0"
  gateway_id             = aws_internet_gateway.gw.id
}
resource "aws_security_group" "node" {
  vpc_id = aws_vpc.atlas.id
  dynamic "ingress" {
    for_each = toset(["22", "443", "6443"])
    content {
      protocol    = "tcp"
      from_port   = tonumber(ingress.value)
      to_port     = tonumber(ingress.value)
      cidr_blocks = [var.admin_cidr]
    }
  }
  egress {
    protocol    = "-1"
    from_port   = 0
    to_port     = 0
    cidr_blocks = ["0.0.0.0/0"]
  }
}
resource "aws_key_pair" "atlas" { public_key = var.public_key }
resource "aws_instance" "server" {
  ami                         = data.aws_ami.ubuntu.id
  instance_type               = "t3.xlarge"
  subnet_id                   = aws_subnet.node.id
  associate_public_ip_address = true
  vpc_security_group_ids      = [aws_security_group.node.id]
  key_name                    = aws_key_pair.atlas.key_name
  metadata_options {
    http_tokens                 = "required"
    http_put_response_hop_limit = 1
  }
  root_block_device {
    volume_size = 60
    volume_type = "gp3"
    encrypted   = true
  }
  tags       = { Name = "atlas-k3s" }
  depends_on = [aws_route.public]
  lifecycle { ignore_changes = [ami] }
}
output "ip" { value = aws_instance.server.public_ip }
