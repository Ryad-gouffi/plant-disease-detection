from django.db import models


class Diagnosis(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('done', 'Done'),
        ('failed', 'Failed'),
    ]

    user_id = models.IntegerField()               # from JWT, no FK to auth DB
    image = models.ImageField(upload_to='diagnoses/')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    disease = models.CharField(max_length=200, blank=True, null=True)
    confidence = models.FloatField(blank=True, null=True)
    error_message = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Diagnosis #{self.id} — user {self.user_id} — {self.status}"