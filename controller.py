"""
VPC NAT Instance Block Controller

Provisions a low-cost three-tier VPC across 2 AZs with a single NAT instance.
Uses an EC2 t4g.nano instead of a NAT Gateway for ~90% cost savings.
Designed for dev environments where cost is the primary concern.
"""

import os
from pathlib import Path
from nexuscore.core.base import BaseBlockController
from nexuscore.core.exceptions import TealsNexusServerException
from nexuscore.support.logging import get_logger
from nexuscore.support.aws.cloudformation import CloudFormationManager


class VpcNatInstanceBlockController(BaseBlockController):

    def __init__(self, plan: dict, stage: str, step: str, context):
        super().__init__(plan, stage, step, context)
        self.logger = get_logger(__name__)

    def _get_build_environment(self) -> str:
        return self.context.get_metadata("build_environment") or os.getenv(
            "BUILD_ENVIRONMENT", "dev"
        )

    def _get_stack_name(self, build_environment: str) -> str:
        return self._prefixed_stack_name("nat", "vpc", build_environment)

    def _build_parameters(self, build_environment: str) -> list:
        vpc_cidr = self.get_property("vpc_cidr", raise_exception=False, default="10.0.0.0/16")
        nat_instance_type = self.get_property(
            "nat_instance_type", raise_exception=False, default="t4g.nano"
        )
        nat_key_pair = self.get_property("nat_key_pair", raise_exception=False, default="")

        return [
            {"ParameterKey": "BuildEnv", "ParameterValue": build_environment},
            {"ParameterKey": "VpcCidr", "ParameterValue": str(vpc_cidr)},
            {"ParameterKey": "NatInstanceType", "ParameterValue": str(nat_instance_type)},
            {"ParameterKey": "NatKeyPair", "ParameterValue": str(nat_key_pair or "")},
        ]

    def create(self):
        self.logger.info("Creating VPC with NAT instance infrastructure")

        build_environment = self._get_build_environment()
        stack_name = self._get_stack_name(build_environment)

        template_path = Path(__file__).parent / "stack.yml"
        if not template_path.exists():
            raise TealsNexusServerException(f"CloudFormation template not found: {template_path}")

        with open(template_path, "r") as f:
            template_body = f.read()

        parameters = self._build_parameters(build_environment)

        region = self.get_property("region", raise_exception=False)

        tags = [
            {"Key": "ManagedBy", "Value": "TealsNexus"},
            {"Key": "Environment", "Value": build_environment},
            {"Key": "Block", "Value": "vpc_nat_instance"},
        ]

        cfn_manager = CloudFormationManager(region_name=region)

        try:
            cfn_manager.create_cfn_stack(
                stack_name=stack_name,
                cfn_code=template_body,
                parameters=parameters,
                tags=tags,
                wait=True,
            )
            self.logger.info(f"VPC stack {stack_name} created successfully")
            self.report_done(metadata={"stack_name": stack_name})

        except TealsNexusServerException:
            raise
        except Exception as e:
            self.logger.error(f"Error creating VPC stack: {e}")
            self.report_error(metadata={"error": str(e)})
            raise TealsNexusServerException(f"Failed to create VPC stack: {e}")

    def update(self):
        self.logger.info("Updating VPC with NAT instance infrastructure")
        self.create()

    def delete(self):
        self.logger.info("Deleting VPC with NAT instance infrastructure")

        build_environment = self._get_build_environment()
        stack_name = self._get_stack_name(build_environment)
        region = self.get_property("region", raise_exception=False)

        cfn_manager = CloudFormationManager(region_name=region)

        try:
            self.logger.info(f"Deleting stack: {stack_name}")
            cfn_manager.delete_cfn_stack(stack_name, wait=True)
            self.logger.info(f"VPC stack {stack_name} deleted successfully")
            self.report_delete_complete()

        except Exception as e:
            self.logger.error(f"Error deleting VPC stack {stack_name}: {e}")
            raise TealsNexusServerException(f"Failed to delete VPC stack: {e}")
