# Лабораторная работа №7 — IaC + CI/CD GitOps

- StudentID: 230240
- GitHub: DualSense01
- Вариант: 35 (tool=terraform, app=rules, ns=gitops35, port=8115, replicas=3)
- Slug: 230240-v35
- Дата: <ДАТА>
- Инструмент IaC: **terraform**
- Версии: Docker <..>, kubectl <..>, kind <..>, terraform <..>, Argo CD <..>
- Рабочий репозиторий: https://github.com/DualSense01/rsiot-gitops-lab7   <!-- TODO: заменить -->

Приложение — сервис правил «СмартДома» (FastAPI + PostgreSQL) из лабораторной работы 5,
перенастроенный под вариант 35 (порт 8115, 3 реплики, namespace gitops35).

## Структура
- `terraform/` — namespace `gitops35` и ConfigMap `rules-variant` (HCL).
- `app/` — код сервиса, тесты, Dockerfile (копия `app/` рабочего репозитория).
- `infra/` — манифесты, за которыми следит Argo CD: configmap, secret, postgres, deployment, service.
- `argocd/application.yaml` — Application (automated + selfHeal).
- `ci/ci.yml` — копия `.github/workflows/ci.yml` рабочего репозитория.

## Команды
```powershell
kind create cluster --name gitops-lab
cd task_07/src/terraform
terraform init
terraform plan -no-color | Out-File -Encoding utf8 plan.txt
terraform apply
terraform plan -no-color | Out-File -Encoding utf8 plan2.txt   # No changes
kubectl apply -f ../argocd/application.yaml
kubectl -n gitops35 port-forward svc/rules 8115:8115
Invoke-RestMethod http://localhost:8115/
```
