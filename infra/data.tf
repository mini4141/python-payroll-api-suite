# ---------------------------------------------------------------- RDS PostgreSQL 16 (private: only the EKS cluster security group may connect)
resource "random_password" "db" {
  length  = 24
  special = false
}

resource "random_password" "app" {
  for_each = toset(["jwt", "payload", "demo", "cms_admin"])
  length   = 24
  special  = false
}

resource "aws_security_group" "db" {
  name_prefix = "${var.name}-db-"
  vpc_id      = aws_vpc.main.id
  description = "PostgreSQL, reachable from the EKS nodes only"
  ingress {
    description     = "postgres from EKS"
    from_port       = 5432
    to_port         = 5432
    protocol        = "tcp"
    security_groups = [aws_eks_cluster.main.vpc_config[0].cluster_security_group_id]
  }
  lifecycle { create_before_destroy = true }
}

resource "aws_db_subnet_group" "main" {
  name       = var.name
  subnet_ids = aws_subnet.public[*].id
}

resource "aws_db_instance" "main" {
  identifier              = var.name
  engine                  = "postgres"
  engine_version          = "16"
  instance_class          = "db.t4g.micro"
  allocated_storage       = 20
  storage_type            = "gp3"
  db_name                 = "payroll"
  username                = "payroll"
  password                = random_password.db.result
  db_subnet_group_name    = aws_db_subnet_group.main.name
  vpc_security_group_ids  = [aws_security_group.db.id]
  publicly_accessible     = false
  multi_az                = false
  backup_retention_period = 0
  skip_final_snapshot     = true
  deletion_protection     = false
  apply_immediately       = true
}

# ---------------------------------------------------------------- Secrets Manager: the pods' environment (read by an init container through IRSA)
resource "aws_secretsmanager_secret" "app" {
  name                    = "${var.name}/app-env"
  recovery_window_in_days = 0
}

resource "aws_secretsmanager_secret_version" "app" {
  secret_id = aws_secretsmanager_secret.app.id
  secret_string = join("\n", [
    "DATABASE_URL=postgresql+asyncpg://payroll:${random_password.db.result}@${aws_db_instance.main.address}:5432/payroll",
    # RDS for PostgreSQL 16 enforces TLS; node-postgres needs it asked for (asyncpg negotiates it itself)
    "DATABASE_URI=postgresql://payroll:${random_password.db.result}@${aws_db_instance.main.address}:5432/cms?sslmode=no-verify",
    "JWT_SECRET=${random_password.app["jwt"].result}",
    "PAYLOAD_SECRET=${random_password.app["payload"].result}",
    "DEMO_PASSWORD=${random_password.app["demo"].result}",
    "CMS_ADMIN_PASSWORD=${random_password.app["cms_admin"].result}",
    "",
  ])
}
