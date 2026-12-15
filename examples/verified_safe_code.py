from axioma.contracts import ensures

@ensures("result >= 0")
def apply_discount_safe(price: int, coupon: int) -> int:
    # Patched after Axioma CEGIS counterexample (price=1, coupon=2)
    if price > 0 and coupon > 0:
        if coupon >= price:
            return 0
        return price - coupon
    return 0
