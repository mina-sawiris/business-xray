# neamat:
1- I compared the promised and actual delivery date of every order and marked each order as on_time, late or unknown. The script is **src\analytics\stage2\analyze_delivery.py**.<br>
2- late means the customer delivery date is after the estimated delivery date (dates are compared, not times). unknown means the order was not delivered or has no delivery date, and the column delivery_unknown_reason gives the cause.<br>
3- I checked the carrier pickup time against the item shipping deadline only for orders with one seller. The other orders get handoff_status unknown, and handoff_unknown_reason gives the cause.<br>
4- missing and inconsistent dates are flagged in the flag_* columns, has_date_issue and date_issues.<br>
5- the results are saved in **data\stage2\delivery\order_delivery.csv** (one row per order, 99,441 rows) and **data\stage2\delivery\delivery_summary.csv** (counts with denominators).<br>
6- main result: late delivery rate 6.77% (6,534 of 96,470 delivered orders with a delivery date). 2,971 orders have an unknown outcome.<br>
7- the loader **src\db\load_stage2_delivery.py** creates the tables order_delivery and delivery_summary and can run twice without duplicating orders. Run it with: python -m src.db.load_stage2_delivery<br>
8- details and key numbers are in **docs/stage2_analysis/delivery_outcomes.md**.<br>