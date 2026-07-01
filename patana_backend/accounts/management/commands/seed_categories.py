from django.core.management.base import BaseCommand
from accounts.models import ServiceCategory, GigCategory


class Command(BaseCommand):
    help = 'Seed initial Service and Gig categories'

    def handle(self, *args, **kwargs):
        service_categories = [
            ('Umeme', 'Electrical', '⚡'),
            ('Mabomba', 'Plumbing', '🚿'),
            ('Useremala', 'Carpentry', '🪚'),
            ('Ujenzi na Upakaji Rangi', 'Construction & Painting', '🏗️'),
            ('Friji na AC', 'Refrigeration & AC', '❄️'),
            ('Ufundi wa Simu na Elektroniki', 'Phone & Electronics', '📱'),
            ('Ufundi wa Milango na Madirisha', 'Doors & Windows', '🪟'),
        ]
        for sw, en, icon in service_categories:
            ServiceCategory.objects.get_or_create(name_sw=sw, name_en=en, icon=icon)

        gig_categories = [
            ('Usafi wa Nyumba', 'House Cleaning', '🧹'),
            ('Kupika / Catering', 'Cooking / Catering', '🍲'),
            ('Kulinda Mtoto', 'Babysitting', '🧒'),
            ('Kubeba Mizigo', 'Moving / Loading', '📦'),
            ('Ulinzi wa Tukio', 'Event Security', '🛡️'),
            ('Ujumbe / Delivery', 'Delivery', '🛵'),
            ('Uandishi / Kazi za Ofisi', 'Office / Admin Work', '📝'),
        ]
        for sw, en, icon in gig_categories:
            GigCategory.objects.get_or_create(name_sw=sw, name_en=en, icon=icon)

        self.stdout.write(self.style.SUCCESS('Categories zimewekwa kikamilifu!'))