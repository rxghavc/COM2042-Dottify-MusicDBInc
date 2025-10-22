from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator

# Create your models here.

class Rating(models.Model):
    """
    Rating's have the following ORM characteristics:
    - A single numeric value representing the rating (0 to 5)
    - Rating values can only increase in increments of 0.5
    - Ratings can be expressed with one digit and one decimal place (e.g. 4.5, 3.0, 2.5)
    - Invalid ratings have to raise a ValidationError when we validate the model in test case
    """
    def validate_stars(value):
        if value < 0 or value > 5:
            raise ValidationError(_('%(value)s is out of range (must be between 0 and 5).'),params={'value': value})
        if (value * 10) % 5 != 0:
            raise ValidationError(_('%(value)s is not a valid increment (must be in 0.5 steps).'),params={'value': value})
    
    stars = models.DecimalField(
        max_digits=2,
        decimal_places=1,
        validators=[
            MinValueValidator(0.0),
            MaxValueValidator(5.0),
            validate_stars
        ]
    )

class Comment(models.Model):
    """
    Comment's have the following ORM characteristics:
    - a variable-length text field representing the comment body description. Max 800 characters for CharFields
    - Comment class has no relationships to other entities
    """
    comment_text = models.CharField(max_length=800)