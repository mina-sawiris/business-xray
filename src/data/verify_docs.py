import sys
from pathlib import Path

import pandas as pd

DATA = Path(sys.argv[1] if len(sys.argv) > 1 else "data/processed")
ZIPS = {
    "customer_zip_code_prefix": str,
    "seller_zip_code_prefix": str,
    "geolocation_zip_code_prefix": str,
}


def load(name):
    return pd.read_csv(DATA / f"{name}.csv", dtype=ZIPS)


orders = load("orders")
items = load("order_items")
pay = load("order_payments")
rev = load("order_reviews")
cust = load("customers")
sell = load("sellers")
prod = load("products")
trans = load("product_category_translation")
geo = load("geolocation")

results = []


def check(name, actual, expected):
    ok = actual == expected
    results.append(ok)
    print(f"{'PASS' if ok else 'FAIL'}  {name}: {actual} (expected {expected})")


check("rows orders", len(orders), 99441)
check("rows order_items", len(items), 112650)
check("rows order_payments", len(pay), 103886)
check("rows order_reviews", len(rev), 98673)
check("rows customers", len(cust), 99441)
check("rows sellers", len(sell), 3095)
check("rows products", len(prod), 32951)
check("rows translation", len(trans), 74)
check("rows geolocation", len(geo), 19011)

check("PK orders", orders.order_id.is_unique, True)
check("PK items", not items.duplicated(["order_id", "order_item_id"]).any(), True)
check("PK payments", not pay.duplicated(["order_id", "payment_sequential"]).any(), True)
check("PK reviews", rev.order_id.is_unique, True)
check("PK customers", cust.customer_id.is_unique, True)
check("PK sellers", sell.seller_id.is_unique, True)
check("PK products", prod.product_id.is_unique, True)
check("PK translation", trans.product_category_name.is_unique, True)
check("PK geolocation", geo.geolocation_zip_code_prefix.is_unique, True)

check("FK orders.customer_id", int((~orders.customer_id.isin(cust.customer_id)).sum()), 0)
check("FK items.order_id", int((~items.order_id.isin(orders.order_id)).sum()), 0)
check("FK items.product_id", int((~items.product_id.isin(prod.product_id)).sum()), 0)
check("FK items.seller_id", int((~items.seller_id.isin(sell.seller_id)).sum()), 0)
check("FK payments.order_id", int((~pay.order_id.isin(orders.order_id)).sum()), 0)
check("FK reviews.order_id", int((~rev.order_id.isin(orders.order_id)).sum()), 0)
check(
    "FK products.category",
    int((~prod.product_category_name.isin(trans.product_category_name)).sum()),
    0,
)

check("orders.customer_id unique", orders.customer_id.is_unique, True)
check("orders with items", items.order_id.nunique(), 98666)
check("orders without items", len(orders) - items.order_id.nunique(), 775)
check("orders with payments", pay.order_id.nunique(), 99440)
check("orders without review", len(orders) - rev.order_id.nunique(), 768)
check("max items per order", int(items.groupby("order_id").size().max()), 21)
check("max payments per order", int(pay.groupby("order_id").size().max()), 29)
check("products used in items", items.product_id.nunique(), 32951)
check("sellers used in items", items.seller_id.nunique(), 3095)
check("categories used", prod.product_category_name.nunique(), 74)
check("unique customers", cust.customer_unique_id.nunique(), 96096)
check("repeat customers", int((cust.customer_unique_id.value_counts() > 1).sum()), 2997)
check(
    "orders with more than one seller",
    int((items.groupby("order_id").seller_id.nunique() > 1).sum()),
    1278,
)

check("sum price", round(items.price.sum(), 2), 13591643.70)
check("sum freight", round(items.freight_value.sum(), 2), 2251909.54)
check("sum payment", round(pay.payment_value.sum(), 2), 16008872.12)

status = orders.order_status.value_counts()
check("delivered", int(status["delivered"]), 96478)
check("canceled", int(status["canceled"]), 625)
check("has_timestamp_issue", int(orders.has_timestamp_issue.sum()), 1397)

check("score 5", int((rev.review_score == 5).sum()), 57008)
check("score 1", int((rev.review_score == 1).sum()), 11363)
check("has_comment", int(rev.has_comment.sum()), 40748)
check("distinct review_id", rev.review_id.nunique(), 98095)
check(
    "comments with line breaks",
    int(rev.review_comment_message.dropna().str.contains("[\r\n]").sum()),
    2686,
)

first = pay.groupby("order_id").payment_sequential.min()
check("orders without payment_sequential 1", int((first != 1).sum()), 80)

gaps = items.groupby("order_id").order_item_id.agg(lambda s: s.max() != len(s))
check("orders with item sequence gaps", int(gaps.sum()), 0)

customers_unmatched = ~cust.customer_zip_code_prefix.isin(geo.geolocation_zip_code_prefix)
check("customer prefixes without geolocation", cust.loc[customers_unmatched, "customer_zip_code_prefix"].nunique(), 158)
sellers_unmatched = ~sell.seller_zip_code_prefix.isin(geo.geolocation_zip_code_prefix)
check("seller prefixes without geolocation", sell.loc[sellers_unmatched, "seller_zip_code_prefix"].nunique(), 7)

month = orders.order_purchase_timestamp.str[:7]
check("orders outside 2017-01..2018-08", int(((month < "2017-01") | (month > "2018-08")).sum()), 349)

print()
print(f"{sum(results)} of {len(results)} checks passed")
sys.exit(0 if all(results) else 1)
