"""External context for the system prompt: known events in Brazil and facts about how the data was collected.

Curated by the team instead of live web search: each item was checked against the source linked next to it.
The model may use these only to suggest possible explanations for patterns it found with its tools.
Keep items short, dated and sourced. Do not add numbers that could be mistaken for dataset figures.
"""

EXTERNAL_CONTEXT = """\
HOW THE DATA WAS COLLECTED
- Olist sends the customer a satisfaction survey by email when the order is delivered or when the estimated
  delivery date passes, whichever comes first. So a review can be written before the order arrives; this is
  why "order not received" complaints are common.
  Source: Olist dataset description on Kaggle, https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce
- Olist connects small sellers to large Brazilian marketplaces; one order can contain items from several sellers.
  Source: same Kaggle page.

KNOWN EVENTS THAT CAN AFFECT ORDERS AND DELIVERIES (Brazil, 2016-2018)
- Carnival: 25-28 Feb 2017 and 10-13 Feb 2018 (Ash Wednesday 1 Mar 2017 and 14 Feb 2018). Reduced activity
  and slower logistics around these days.
- Correios (national postal service) strike: about 19-20 Sep to 6 Oct 2017, work resumed 9 Oct 2017. Delivery
  delays were reported. Source: https://agenciabrasil.ebc.com.br/radioagencia-nacional/geral/audio/2017-09/correios-permanecem-em-greve-continua-atraso-na-entrega-de
- Black Friday: Friday 24 Nov 2017, start of the year-end peak; Christmas season follows in December.
  Higher order volumes can strain sellers and carriers.
- Correios strike over health-plan changes: 12-13 Mar 2018 (short, partial).
  Source: https://exame.com/brasil/trabalhadores-dos-correios-entram-em-greve-nesta-segunda-feira/
- Nationwide truck drivers' strike: 21 May to about 1-2 Jun 2018. Roads were blocked and fuel ran short across
  Brazil, disrupting freight. Source: https://en.wikipedia.org/wiki/2018_Brazil_truck_drivers%27_strike"""
