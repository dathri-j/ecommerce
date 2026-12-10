from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand
from accounts.permissions import ROLE_ACCESS

class Command(BaseCommand):
    help = "Create the 5 admin role groups"
    def handle(self, *a, **k):
        for name in ROLE_ACCESS: Group.objects.get_or_create(name=name)
        self.stdout.write("Roles ready: " + ", ".join(ROLE_ACCESS))
