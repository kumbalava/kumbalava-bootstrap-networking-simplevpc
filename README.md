# Simple VPC

A low-cost three-tier VPC across two Availability Zones (public, private app, private db) with one NAT instance.

`bootstrap-networking-simplevpc` · Kumbalava Blocks Catalogue · published by Teals

## What it does

Creates a VPC across two Availability Zones with six subnets: public, private app, and private database in each zone. One NAT instance (Amazon Linux 2023 on `t4g.nano`, with an Elastic IP) in the first zone gives the private subnets outbound internet access. It also creates an app security group, a database security group that accepts MySQL and PostgreSQL from the app group, and a DB subnet group.

Use it for development and test environments where one NAT instance is an acceptable single point of failure and cost matters more than availability.

| Tier | AZ 1 | AZ 2 |
|------|------|------|
| Public | 10.0.1.0/24 | 10.0.2.0/24 |
| Private app | 10.0.11.0/24 | 10.0.12.0/24 |
| Private db | 10.0.21.0/24 | 10.0.22.0/24 |

## Inputs

| Property | Required | Default | Meaning |
|----------|----------|---------|---------|
| `stack_name_prefix` | yes | | Prefix for the CloudFormation stack name |
| `vpc_cidr` | no | `10.0.0.0/16` | VPC range. Subnets are cut from it as above |
| `nat_instance_type` | no | `t4g.nano` | NAT instance type (ARM/Graviton) |
| `nat_key_pair` | no | | EC2 key pair for SSH to the NAT instance. Leave empty for none |
| `region` | no | the plan's | Region override |

## Outputs

SSM parameters, read by the other networking and database blocks:

| Parameter | Value |
|-----------|-------|
| `/vpc/{env}/vpcid` | VPC id |
| `/vpc/{env}/cidr` | VPC range |
| `/vpc/{env}/subnetids/public` | Public subnet ids (StringList) |
| `/vpc/{env}/subnetids/app` | Private app subnet ids (StringList) |
| `/vpc/{env}/subnetids/db` | Private db subnet ids (StringList) |

CloudFormation output `VpcId`.

## Permissions

CloudFormation, and through it EC2 (VPC, subnets, route tables, internet gateway, security groups, instances, Elastic IPs), RDS (`CreateDBSubnetGroup`), and SSM `PutParameter` on `/vpc/*`. The Kumbalava builder's deploy role has these.

## Example plan

```json
{
  "plan": {
    "name": "bootstrap-networking-simplevpc example",
    "action": "create",
    "environment": "dev"
  },
  "stages": {
    "main": {
      "type": "application",
      "steps": {
        "main": {
          "type": "bootstrap-networking-simplevpc",
          "properties": {
            "stack_name_prefix": "acme-dev"
          }
        }
      }
    }
  }
}
```

## Agent notes

- Deploy this first. `bootstrap-networking-securitygroups` and `database-postgres-rds` read its SSM parameters.
- One VPC per environment: the parameters are keyed by environment, so a second run in the same environment updates this VPC.
- `vpc_cidr` cannot change after create without replacing the VPC and everything in it.
- Delete it last, after every block that uses its subnets.
