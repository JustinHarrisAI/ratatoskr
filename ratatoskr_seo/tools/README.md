# tools

The files in this folder are copied from the agent's `tools/` at publish time.
Do not edit them here. For local development run `python sync_tools.py` from this folder to refresh the copies.

| Tool | Paid | What it does |
|---|---|---|
| `ai_rival_map.py` | yes | Asks three AI answer engines your money terms and records who they cite. |
| `citation_hunter.py` | yes | Scores the pages the engines cite and says which one to displace. |
| `prospect_xray.py` | yes | One page that shows whether AI names a business. |
| `answer_sim.py` | no, needs the `[sim]` extra | Simulates an answer engine over your pages. |
| `ai_market_index.py` | yes | Market level AI citation index. |

Every paid tool reads your DataForSEO balance first and refuses a call that would pass the cap or drop the balance under the floor.
