output "cluster_name" { value = aws_eks_cluster.main.name }
output "ecr_py" { value = aws_ecr_repository.repo["py"].repository_url }
output "ecr_web" { value = aws_ecr_repository.repo["web"].repository_url }
output "ecr_registry" { value = split("/", aws_ecr_repository.repo["py"].repository_url)[0] }
output "app_role_arn" { value = aws_iam_role.app.arn }
output "fluent_bit_role_arn" { value = aws_iam_role.fluent_bit.arn }
output "log_group" { value = aws_cloudwatch_log_group.containers.name }
output "app_secret_id" { value = aws_secretsmanager_secret.app.name }
output "bucket" { value = aws_s3_bucket.payslips.bucket }
output "db_endpoint" { value = aws_db_instance.main.address }
output "vpc_id" { value = aws_vpc.main.id }
output "demo_password" {
  value     = random_password.app["demo"].result
  sensitive = true
}
output "cms_admin_password" {
  value     = random_password.app["cms_admin"].result
  sensitive = true
}
