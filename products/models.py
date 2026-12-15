from decimal import Decimal
from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Avg, Count
from django.utils.text import slugify


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(unique=True, blank=True)
    def save(self, *a, **k):
        self.slug = self.slug or slugify(self.name); super().save(*a, **k)
    def __str__(self): return self.name


class SubCategory(models.Model):
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name="subcategories")
    name = models.CharField(max_length=100)
    class Meta: unique_together = ("category", "name")
    def __str__(self): return f"{self.category} / {self.name}"


class Brand(models.Model):
    name = models.CharField(max_length=100, unique=True)
    def __str__(self): return self.name


class Product(models.Model):
    name = models.CharField(max_length=200, db_index=True)
    slug = models.SlugField(unique=True, blank=True, max_length=220)
    description = models.TextField(blank=True)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="products")
    subcategory = models.ForeignKey(SubCategory, null=True, blank=True, on_delete=models.SET_NULL)
    brand = models.ForeignKey(Brand, null=True, blank=True, on_delete=models.SET_NULL)
    discount_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0,
                                           validators=[MinValueValidator(0), MaxValueValidator(90)])
    is_featured = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True, db_index=True)  # soft delete
    view_count = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["is_active", "category"])]
    def save(self, *a, **k):
        if not self.slug:
            base = slugify(self.name) or "product"; slug, i = base, 1
            while Product.objects.filter(slug=slug).exists():
                i += 1; slug = f"{base}-{i}"
            self.slug = slug
        super().save(*a, **k)
    def rating_stats(self):
        r = self.reviews.filter(is_approved=True)
        agg = r.aggregate(avg=Avg("rating"), n=Count("id"))
        dist = {i: r.filter(rating=i).count() for i in range(1, 6)}
        return {"average": round(agg["avg"] or 0, 2), "count": agg["n"], "distribution": dist}
    def __str__(self): return self.name


class ProductVariant(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="variants")
    sku = models.CharField(max_length=60, unique=True)
    size = models.CharField(max_length=30, blank=True, db_index=True)
    color = models.CharField(max_length=30, blank=True, db_index=True)
    price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))])
    is_active = models.BooleanField(default=True)
    class Meta: unique_together = ("product", "size", "color")
    @property
    def final_price(self):
        d = self.product.discount_percent or 0
        return (self.price * (Decimal(100) - d) / Decimal(100)).quantize(Decimal("0.01"))
    def __str__(self): return self.sku


class ProductImage(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(upload_to="products/", blank=True, null=True)   # uploaded file (optional)
    image_url = models.URLField(max_length=500, blank=True)                    # remote photo (optional)
    credit = models.CharField(max_length=120, blank=True)
    is_primary = models.BooleanField(default=False)
    @property
    def src(self):
        return self.image_url or (self.image.url if self.image else "")


class Inventory(models.Model):
    variant = models.OneToOneField(ProductVariant, on_delete=models.CASCADE, related_name="inventory")
    opening_stock = models.PositiveIntegerField(default=0)
    available_stock = models.PositiveIntegerField(default=0)
    reserved_stock = models.PositiveIntegerField(default=0)
    sold_stock = models.PositiveIntegerField(default=0)
    returned_stock = models.PositiveIntegerField(default=0)
    low_stock_threshold = models.PositiveIntegerField(default=5)
    class Meta:
        verbose_name_plural = "inventory"
        constraints = [models.CheckConstraint(condition=models.Q(available_stock__gte=0), name="inv_available_nonneg")]
    @property
    def is_low(self): return self.available_stock <= self.low_stock_threshold


class Review(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="reviews")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    rating = models.PositiveSmallIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)])
    title = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    verified_purchase = models.BooleanField(default=True)
    is_approved = models.BooleanField(default=False)  # moderation
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        unique_together = ("product", "user")
        ordering = ["-created_at"]


class ReviewImage(models.Model):
    review = models.ForeignKey(Review, on_delete=models.CASCADE, related_name="images")
    image = models.ImageField(upload_to="reviews/")


class ReviewVote(models.Model):
    review = models.ForeignKey(Review, on_delete=models.CASCADE, related_name="votes")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    helpful = models.BooleanField()
    class Meta: unique_together = ("review", "user")
