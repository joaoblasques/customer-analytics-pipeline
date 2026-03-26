with fct_lineitem as (
    select *
    from {{ ref('fct_lineitem') }}
)

select
    order_key,
    line_number
from fct_lineitem
