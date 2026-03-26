with orders as (
    select *
    from {{ ref('fct_orders') }}
),

customers as (
    select *
    from {{ ref('dim_customer') }}
)

select
    c.region_name,
    sum(o.total_price)                                          as total_revenue,
    count(distinct o.order_key)                                 as num_orders,
    count(distinct o.customer_key)                              as num_customers,
    round(sum(o.total_price) / count(distinct o.order_key), 2)  as avg_order_value
from orders as o
join customers as c on o.customer_key = c.customer_key
group by c.region_name
order by total_revenue desc
