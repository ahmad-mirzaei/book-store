
from books.models import Book


class Cart:
    def __init__(self, request):
        self.session = request.session
        self.cart = self.session.get("cart", {})

        if not isinstance(self.cart, dict):
            self.cart = {}

        # حذف داده‌های نامعتبر از Session
        cleaned_cart = {}

        for book_id, item in self.cart.items():
            if (
                isinstance(book_id, str)
                and isinstance(item, dict)
                and isinstance(item.get("quantity"), int)
                and not isinstance(item.get("quantity"), bool)
                and item["quantity"] > 0
            ):
                cleaned_cart[book_id] = {
                    "quantity": item["quantity"]
                }

        self.cart = cleaned_cart
        self.session["cart"] = self.cart

    def add(self, book, quantity=1, override_quantity=False):
        if not isinstance(quantity, int) or isinstance(quantity, bool) or quantity < 1:
            raise ValueError("Invalid quantity")

        book_id = str(book.id)

        current_quantity = self.cart.get(
            book_id, {}
        ).get("quantity", 0)

        new_quantity = quantity if override_quantity else current_quantity + quantity

        if new_quantity > book.stock:
            raise ValueError("Insufficient stock")

        self.cart[book_id] = {"quantity": new_quantity}
        self.save()

    def remove(self, book):
        book_id = str(book.id)

        if book_id in self.cart:
            del self.cart[book_id]
            self.save()

    def save(self):
        self.session["cart"] = self.cart
        self.session.modified = True

    def clear(self):
        self.session.pop("cart", None)
        self.cart = {}
        self.session.modified = True

    def __iter__(self):
        book_ids = self.cart.keys()

        books = Book.objects.filter(
            id__in=book_ids,
            is_active=True
        )

        for book in books:
            item = self.cart[str(book.id)].copy()
            item["book"] = book
            item["price"] = book.price
            item["total_price"] = book.price * item["quantity"]
            yield item

    def __len__(self):
        return sum(
            item["quantity"]
            for item in self.cart.values()
        )

    def get_total_price(self):
        return sum(
            item["total_price"]
            for item in self
        )
