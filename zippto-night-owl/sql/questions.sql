-- Q1. Delivered orders after cleaning
select count(*) as orders from o;

-- Q2. Net GMV by city since launch (₹)
select city, round(sum(gmv-refund),2) as net_gmv from o where since_launch=1 group by 1 order by 2 desc;

-- Q3. Night share of orders (%)
select round(100*avg(is_night),2) as pct from o where since_launch=1;

-- Q4. AOV night and day (₹)
select case when is_night=1 then 'Night' else 'Day' end as period, round(avg(gmv),2) as aov from o where since_launch=1 group by 1 order by 1;

-- Q5. On-time % night and day
select case when is_night=1 then 'Night' else 'Day' end as period, round(100*avg(on_time),2) as pct from o where since_launch=1 group by 1 order by 1;

-- Q6. Contribution margin per order (₹)
select case when is_night=1 then 'Night' else 'Day' end as period, round(avg(contribution_margin),2) as margin from o where since_launch=1 group by 1 order by 1;

-- Q7. Most negative night margin city (₹ per order)
select city, round(avg(contribution_margin),2) as margin from o where since_launch=1 and is_night=1 group by 1 order by 2;

-- Q8. Night repeat rate (%)
select round(100*avg((n>=2)::int),2) as pct from (select customer_id, count(*) n from o where since_launch=1 and is_night=1 group by 1);

-- Q9. Refund rate night and day (%)
select case when is_night=1 then 'Night' else 'Day' end as period, round(100*sum(refund)/sum(gmv),2) as pct from o where since_launch=1 group by 1 order by 1;

-- Q10. Duplicate order rows removed
select count(*)-count(distinct order_id) as duplicates from raw;

-- Q11. Raw rows stamped in UTC
select count(*) as utc_rows from raw where created_at like '%Z';

-- Q12. Night orders per assigned user and lift
with n as (select customer_id, count(*) k from o where since_launch=1 and is_night=1 group by 1),
g as (select experiment_group, avg(coalesce(k,0)) as per_user from e left join n using(customer_id) group by 1)
select experiment_group, round(per_user,4) as per_user, round(100*(per_user/(select per_user from g where experiment_group='control')-1),2) as lift_pct from g order by 1;