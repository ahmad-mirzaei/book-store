def order_matches_cart(order, cart, user):
    """آیا سفارش در انتظار هنوز با سبد، قیمت‌ها و پروفایل یکسان است؟"""
    order_items = {
        str(item.book_id): (item.quantity, item.price)
        for item in order.items.all()
    }
    cart_items = {
        str(item["book"].id): (item["quantity"], item["price"])
        for item in cart
    }

    # کتاب غیرفعال در پیمایش سبد برنمی‌گردد
    if len(cart_items) != len(cart.cart) or order_items != cart_items:
        return False

    return all(
        getattr(order, field) == getattr(user, field)
        for field in ("full_name", "phone", "address", "postal_code")
    )
