from datasentinel_core.knowledge import search_knowledge

for hit in search_knowledge("Is it a problem if an order has no items?"):
    print(f"--- {hit['source']}\n{hit['text']}\n")