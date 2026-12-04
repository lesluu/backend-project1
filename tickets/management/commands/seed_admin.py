import os
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from tickets.models import UserProfile


class Command(BaseCommand):
    help = "Создаёт admin-пользователя из ENV"

    def handle(self, *args, **options):
        username = os.getenv("ADMIN_USERNAME", "admin")
        password = os.getenv("ADMIN_PASSWORD", "admin-test-pass")
        email = os.getenv("ADMIN_EMAIL", "admin@example.com")

        user, created = User.objects.get_or_create(
            username=username,
            defaults={"email": email, "is_staff": True, "is_superuser": True},
        )
        if created:
            user.set_password(password)
            user.save()
            self.stdout.write(self.style.SUCCESS(f"Admin '{username}' создан"))
        else:
            self.stdout.write(self.style.WARNING(f"Admin '{username}' уже существует"))

        UserProfile.objects.get_or_create(user=user, defaults={"role": "admin"})