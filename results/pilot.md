# Two-task results

| Profile | Native solves | Total tokens | Cached input | Fresh input | Output | Mean seconds | Shell calls |
| --- | --- | --- | --- | --- | --- | --- | --- |
| vanilla | 2/2 | 142,992 | 130,201 | 11,672 | 1,119 | 29.61 | 9 |
| rtk | 2/2 | 178,419 | 164,199 | 12,892 | 1,328 | 32.58 | 11 |
| headroom | 2/2 | 246,309 | 215,169 | 29,270 | 1,870 | 51.51 | 16 |
| meter | 2/2 | 189,567 | 175,117 | 13,118 | 1,332 | 33.07 | 12 |
| batched | 2/2 | 127,181 | 115,864 | 10,398 | 919 | 24.2 | 7 |

## Per attempt

| Profile | Task | Tests passed | Total tokens | Generation seconds | Evaluation seconds | Tool invocations¹ |
| --- | --- | --- | --- | --- | --- | --- |
| headroom | django__django-14089 | 44/44 | 62,225 | 25.97 | 0.37 | 0 |
| headroom | pallets__flask-5014 | 60/60 | 184,084 | 76.4 | 0.29 | 0 |
| meter | django__django-14089 | 44/44 | 64,412 | 25.16 | 0.36 | 1 |
| meter | pallets__flask-5014 | 60/60 | 125,155 | 40.39 | 0.23 | 2 |
| rtk | django__django-14089 | 44/44 | 50,912 | 21.01 | 0.38 | 3 |
| rtk | pallets__flask-5014 | 60/60 | 127,507 | 43.52 | 0.25 | 5 |
| vanilla | django__django-14089 | 44/44 | 63,230 | 26.23 | 0.37 | 0 |
| vanilla | pallets__flask-5014 | 60/60 | 79,762 | 32.39 | 0.24 | 0 |
| batched | django__django-14089 | 44/44 | 63,830 | 24.64 | 0.36 | 0 |
| batched | pallets__flask-5014 | 60/60 | 63,351 | 23.16 | 0.24 | 0 |

¹ Count of completed shell commands mentioning rtk or context-meter. Proxy activity is measured separately. Times exclude environment preparation and checkout. The model is gpt-6.3-astra throughout. Read [method and limitations](../VERIFIED.md) before interpreting these results.
