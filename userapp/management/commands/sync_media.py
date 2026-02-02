import os
import shutil
from django.core.management.base import BaseCommand
from django.conf import settings
from userapp.models import Product, Category

class Command(BaseCommand):
    help = 'Sync images from static/images to media/ database entries'

    def handle(self, *args, **options):
        static_images_dir = os.path.join(settings.BASE_DIR, 'static', 'images')
        media_products_dir = os.path.join(settings.MEDIA_ROOT, 'products')
        media_categories_dir = os.path.join(settings.MEDIA_ROOT, 'categories')

        os.makedirs(media_products_dir, exist_ok=True)
        os.makedirs(media_categories_dir, exist_ok=True)

        if not os.path.exists(static_images_dir):
            self.stdout.write(self.style.ERROR(f"Static images directory not found at {static_images_dir}"))
            return

        # Specific manual mapping for better accuracy
        manual_product_map = {
            'Premium Cotton Shirt': 'shirt.jpg',
            'Slim Fit Jeans': 'jeans.jpg',
            'Linen Shorts': 'shorts.jpg',
            'Urban Sneakers': 'sneakers.jpg',
            'Classic Loafers': 'casual_shoes.jpg',
            'Sport Runners': 'sports_shoes.jpg',
            'Luxury Watch': 'cartier_watch.jpg',
            'Leather Bag': 'cherry_bag.jpg',
            'Aviator Sunglasses': 'summer_shirt.jpg',
        }

        manual_category_map = {
            'Summer Collection': 'summer_collection.jpg',
            'Footwear': 'footwear.jpg',
            'Accessories': 'accessories.jpg',
            'Bags': 'bags.jpg',
            'Watches': 'watches.jpg',
            'Winter Collection': 'winter.jpg',
            'Sunglasses': 'summer_shirt.jpg'
        }

        images = [f for f in os.listdir(static_images_dir) if f.lower().endswith(('.jpg', '.jpeg', '.png', '.webp'))]

        # Process Manual Product Map
        for prod_name, img_name in manual_product_map.items():
            try:
                prod = Product.objects.get(name=prod_name)
                image_path = os.path.join(static_images_dir, img_name)
                # Fallback to media/products if not in static/images
                if not os.path.exists(image_path):
                    image_path = os.path.join(media_products_dir, img_name)

                if os.path.exists(image_path):
                    target_path = os.path.join(media_products_dir, img_name)
                    if not os.path.exists(target_path):
                        shutil.copy2(image_path, target_path)
                    
                    prod.image = f"products/{img_name}"
                    prod.save()
                    self.stdout.write(self.style.SUCCESS(f"Manually Assigned {img_name} to Product: {prod.name}"))
            except Product.DoesNotExist:
                pass

        # Process Manual Category Map
        for cat_name, img_name in manual_category_map.items():
            try:
                cat = Category.objects.get(name=cat_name)
                image_path = os.path.join(static_images_dir, img_name)
                if not os.path.exists(image_path):
                    image_path = os.path.join(media_categories_dir, img_name)
                
                if os.path.exists(image_path):
                    target_path = os.path.join(media_categories_dir, img_name)
                    if not os.path.exists(target_path):
                        shutil.copy2(image_path, target_path)
                    
                    cat.image = f"categories/{img_name}"
                    cat.save()
                    self.stdout.write(self.style.SUCCESS(f"Manually Assigned {img_name} to Category: {cat.name}"))
            except Category.DoesNotExist:
                pass

        # Dynamic matching for anything else
        for image_name in images:
            image_path = os.path.join(static_images_dir, image_name)
            
            # Skip if already assigned in manual map
            if image_name in manual_product_map.values() or image_name in manual_category_map.values():
                continue

            # Check if any product needs this image (using slug or name)
            for prod in Product.objects.filter(image=''):
                if prod.slug.replace('-', '_') in image_name.lower():
                    target_path = os.path.join(media_products_dir, image_name)
                    shutil.copy2(image_path, target_path)
                    prod.image = f"products/{image_name}"
                    prod.save()
                    self.stdout.write(self.style.SUCCESS(f"Dynamically Assigned {image_name} to Product: {prod.name}"))
                    break

        self.stdout.write(self.style.SUCCESS("Media sync completed."))
