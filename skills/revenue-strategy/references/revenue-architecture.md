# Revenue Architecture

Revenue architecture is the design of how money comes in: which streams exist, which motion produces each one, which segments each motion covers, and who owns the customer at each point. Get this wrong and every downstream number (pipeline, capacity, quota, forecast) is built on the wrong base.

## Step 1: Decompose the Revenue Target

Never plan against a single top-line number. Split it into streams that behave differently.

```
Total revenue = New business + Expansion + Renewal (retained base)

Retained base  = Starting recurring revenue × GRR
Expansion      = Starting recurring revenue × (NRR − GRR)
New business   = Target − Retained base − Expansion
```

| Stream | Driven By | Primary Owner | Leading Indicator |
|--------|-----------|---------------|-------------------|
| New business | Pipeline volume × win rate × deal size | Account executives | Qualified pipeline created |
| Expansion | Adoption, new use cases, seats, upsell | CSMs and/or AEs (define it) | Expansion pipeline, usage growth |
| Renewal | Value delivered, relationship, switching cost | CSMs | Health score, renewal date coverage |
| Services (if any) | Project bookings, utilization, rate | Delivery lead + AE | Signed SOWs, backlog |
| Partner-sourced | Partner pipeline × partner win rate | Partner manager | Registered deals |

**Check:** if the new business number implied by the decomposition exceeds what the last four quarters of pipeline could support, the plan is wrong, not the team.

## Step 2: Choose the Motion per Segment

| Motion | Fits When | Typical ACV | Cost to Serve | Watch Out For |
|--------|-----------|-------------|---------------|---------------|
| **Product-led (self-serve)** | Low setup friction, value visible in days, single user can adopt | Low | Lowest | Free users who never convert; no human sees enterprise signals |
| **Product-led + sales assist** | Self-serve adoption, but larger accounts need procurement, security review, consolidation | Low to mid | Low to mid | Reps chasing accounts that would have converted alone |
| **Inside sales (sales-led, velocity)** | Clear problem, short evaluation, few stakeholders | Mid | Mid | Discounting to hit volume |
| **Field / enterprise (sales-led)** | Many stakeholders, procurement, custom terms, long cycle | High | High | Long cycles that hide stalled deals |
| **Partner-led** | Partners own the relationship or the implementation; reach you can't buy | Varies | Low direct, high management | Channel conflict, weak forecast visibility |
| **Hybrid** | Multiple segments with different buying behavior | Mixed | Mixed | Unclear ownership, double compensation |

**Rule of thumb:** the motion's fully loaded cost to acquire must fit inside the CFO's payback target for that segment. A field motion selling a low-ACV product fails on arithmetic, not effort.

### Motion Selection Questions

1. Can a buyer get value without talking to anyone? If yes, start product-led and add assist.
2. How many people sign off? Three or more decision makers usually means sales-led.
3. Does the buyer need custom terms, security review or procurement? That needs a human.
4. Does implementation require a third party? That is a partner opportunity or a services line.
5. What ACV does the segment support, and what does the motion cost per deal?

## Step 3: Product vs. Services Businesses

The same framework applies, but the mechanics differ.

| Dimension | Product (SaaS) | Services / Consulting |
|-----------|----------------|-----------------------|
| Unit sold | Subscription, seats, usage | Engagement, retainer, time and materials, fixed fee |
| Recurrence | Built in (renewal) | Must be earned (follow-on work, retainers) |
| Capacity constraint | Sellers | Sellers **and** delivery capacity |
| Expansion | Seats, tiers, modules, usage | Follow-on phases, adjacent services, retainers |
| Forecast risk | Close date slip | Close date slip + staffing availability |
| Key metric beyond bookings | NRR | Utilization, backlog months, repeat-client share |
| Who sells | Dedicated sellers | Often seller-doers (practitioners who also sell) |

**Services rule:** never forecast revenue the delivery team cannot staff. Bookings without capacity become delayed revenue and unhappy clients. Review backlog (signed, not yet delivered) in weeks of delivery capacity, alongside pipeline.

**Seller-doer rule:** when practitioners sell, protect selling time explicitly (e.g. a fixed share of hours) and measure their pipeline separately. Otherwise delivery always wins and pipeline dries up one quarter later.

## Step 4: Segment and Assign Coverage

Segment by what changes how the customer buys and how much it costs to serve, not by what is easy to report.

| Segmentation Axis | Use When |
|-------------------|----------|
| Company size (employees, revenue) | Buying complexity scales with size |
| Potential spend (whitespace) | Size is a poor proxy for spend |
| Industry / vertical | Requirements, regulation or language differ materially |
| Geography | Time zone, language, legal entity or currency matter |
| Product line | Products have different buyers |

Coverage model per segment:

| Segment | New Business | Onboarding | Ongoing | Renewal | Expansion |
|---------|--------------|------------|---------|---------|-----------|
| Self-serve / long tail | Product | Product + content | Pooled / digital CS | Automatic | Product prompts, assist rep on signal |
| Mid-market | AE | CSM or onboarding team | CSM (pooled ratio) | CSM | CSM sources, AE closes (or CSM closes) |
| Enterprise / key accounts | AE (named) | Dedicated onboarding | Named CSM | CSM + AE | Named AE + CSM account plan |

Write down, for each segment, **who owns the customer** at each stage. Two owners for one stage means no owner.

## Step 5: Map the Lifecycle Boundaries

Revenue architecture fails at the seams. Define each boundary with an entry condition and an owner.

```
Marketing-qualified → Sales-accepted → Opportunity → Closed-won → Onboarded → Adopted → Renewed / Expanded
   (cmo owns)          (handoff)        (AE owns)      (handoff)    (CSM owns)   (CSM)     (CSM, AE on expansion)
```

| Boundary | Definition Needed | Typical Failure |
|----------|-------------------|-----------------|
| Lead → sales-accepted | What makes a lead qualified, response SLA | Leads ignored or recycled with no feedback |
| Opportunity → closed-won | Exit criteria per stage | Deals jump stages, forecast inflated |
| Closed-won → onboarding | Handoff document, kickoff SLA | Promises made in sales unknown to CS |
| Renewal → expansion | Who sources, who closes, who is paid | Two people paid, or nobody pursues it |

## Outputs

A revenue architecture artifact contains:

- [ ] Revenue target decomposed by stream, with the GRR/NRR assumptions stated
- [ ] Motion per segment, with the reason and the cost-to-acquire check against payback
- [ ] Coverage model table (who owns what, per segment, per lifecycle stage)
- [ ] Lifecycle boundaries with entry conditions and owners
- [ ] For services lines: delivery capacity check against bookings plan
- [ ] Open questions handed to the CFO (pricing, payback targets) and CMO (pipeline sources)

## Pitfalls

| Pitfall | Why It Hurts | Fix |
|---------|--------------|-----|
| One motion for every segment | Overserves small customers, underserves large ones | Motion per segment |
| Adding sales to a product-led motion without rules | Reps take credit for self-serve conversions | Define assist triggers and what counts as sourced |
| Copying another company's motion | Their ACV, cycle and buyers differ | Derive from your own buying evidence |
| Ignoring the retained base in the plan | New business target absorbs churn silently | Decompose the target first |
| Partner motion with no forecast discipline | Partner deals surprise you at quarter end | Deal registration with the same stage criteria |
