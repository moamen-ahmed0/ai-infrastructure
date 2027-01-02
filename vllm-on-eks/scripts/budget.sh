#!/usr/bin/env bash
# Makes a budget of 5 dollars a month. AWS sends you an email at 50% and at 100%.
# It only warns you. It does NOT stop or delete anything.
#
#   scripts/budget.sh you@example.com
set -euo pipefail
EMAIL="${1:?Usage: scripts/budget.sh you@example.com}"

# Who am I? (the number of your AWS account)
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)

# One alert: when the real cost is over this many percent, send an email
alert() {
  echo '{"Notification": {"NotificationType": "ACTUAL", "ComparisonOperator": "GREATER_THAN", "Threshold": '"$1"'},
         "Subscribers": [{"SubscriptionType": "EMAIL", "Address": "'"$EMAIL"'"}]}'
}

aws budgets create-budget --account-id "$ACCOUNT" \
  --budget '{"BudgetName": "vllm-on-eks", "BudgetType": "COST", "TimeUnit": "MONTHLY",
             "BudgetLimit": {"Amount": "5", "Unit": "USD"}}' \
  --notifications-with-subscribers "[$(alert 50), $(alert 100)]"
echo "budget vllm-on-eks is ready: emails at 2.50 and 5 dollars"
