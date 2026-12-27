from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase

from catalog.models import Work

from .models import Review


class ReviewRatingTests(TestCase):
    fixtures = ["demo_data.json"]

    def setUp(self):
        self.work = Work.objects.first()
        self.work.reviews.all().delete()
        self.first_user = get_user_model().objects.create_user(
            email="first-reviewer@example.com", password="test-pass-123"
        )
        self.second_user = get_user_model().objects.create_user(
            email="second-reviewer@example.com", password="test-pass-123"
        )

    def test_work_rating_is_the_average_of_approved_reviews(self):
        Review.objects.create(
            work=self.work,
            user=self.first_user,
            body="نظر اول",
            rating=5,
            is_approved=True,
        )
        Review.objects.create(
            work=self.work,
            user=self.second_user,
            body="نظر دوم",
            rating=4,
            is_approved=True,
        )

        self.work.refresh_from_db()

        self.assertEqual(self.work.rating, Decimal("4.5"))

    def test_unapproved_reviews_do_not_affect_the_average(self):
        Review.objects.create(
            work=self.work,
            user=self.first_user,
            body="نظر تأییدشده",
            rating=5,
            is_approved=True,
        )
        Review.objects.create(
            work=self.work,
            user=self.second_user,
            body="نظر در انتظار بررسی",
            rating=1,
            is_approved=False,
        )

        self.work.refresh_from_db()

        self.assertEqual(self.work.rating, Decimal("5.0"))

    def test_deleting_a_review_recalculates_the_average(self):
        first_review = Review.objects.create(
            work=self.work,
            user=self.first_user,
            body="نظر اول",
            rating=5,
        )
        Review.objects.create(
            work=self.work,
            user=self.second_user,
            body="نظر دوم",
            rating=3,
        )

        first_review.delete()
        self.work.refresh_from_db()

        self.assertEqual(self.work.rating, Decimal("3.0"))
