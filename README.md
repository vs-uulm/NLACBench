# NLACBench

NLACBench is a benchmark for translating natural-language network access control requests into structured policy intents.

- **Input:** a request (its text and the ID of the requesting user) and a knowledge base of the network (subnets, devices, services, users)
- **Output:** the intent: who is allowed or denied access to which service, from which devices, until when, and at what time of day

```mermaid
%%{init: {"flowchart": {"wrappingWidth": 360}}}%%
flowchart LR
    R["<div style='text-align:left'><b>Request</b> from user 3106<br/><i>Please allow access to the HPC Queue Manager for our employee Victoria Ayala until 2026-12-31.</i></div>"]
    K["<div style='text-align:left'><b>Knowledge base</b><br/>Victoria Ayala: user 3109<br/>HPC Queue Manager: service 3204<br/>...</div>"]
    S(["System"])
    I["<div style='text-align:left'><b>Intent</b><br/>action: allow<br/>source_id: 3109<br/>destination_id: 3204<br/>expiry_date: 2026-12-31</div>"]
    R --> S
    K --> S
    S --> I
```

The benchmark contains 450 requests (50 cases × 3 difficulty levels × 3 styles) and a knowledge base of 50 chunks. Chunks 0–4 contain all entities the requests refer to, while chunks 5–49 are distractors to scale the search space (e.g., for RAG approaches).

This is the dataset accompanying the paper:

> **Natural Language Access Control (NLAC): From Help Desk Requests to Structured Policies**
> Jonas Wessner, Tobias Meuser, Janek Schoffit, Dennis Eisermann, Johannes Deger, Björn Scheuermann, Frank Kargl
> arXiv: [https://arxiv.org/abs/2606.06726](https://arxiv.org/abs/2606.06726)

All networks, people, and requests in this dataset are synthetic.

## How to evaluate

1. **Choose the size of the knowledge base**, from chunks 0–4 (minimal) to chunks 0–49 (full).
2. **Shuffle the chunks and the entities**, so that their position does not reveal which of them are relevant. Note that IDs encode the chunk number (e.g., `3204` is in chunk 3). Remap the IDs if your system could exploit this.
3. **Run your system** on the `text` and `requesting_user_id` of each request, together with the shuffled knowledge base. Do not pass it the `explanations`, `relevant_src_chunk`, or `relevant_dest_chunk` of that request.
4. **Compare the output** to the `expected_intent` of the request.

## Download

Download the [latest release](https://github.com/vs-uulm/NLACBench/releases/latest) or clone this repository. The benchmark is in `policy_change_requests.jsonl`, with one request per line.

The results in the paper are based on [v0](https://github.com/vs-uulm/NLACBench/releases/tag/v0).

## Benchmark structure

Each of the 50 base cases is phrased at three difficulty levels and rendered in three styles, resulting in 450 requests.

**Difficulty** determines how the request refers to the information needed to solve it:

- `contextless`: entities are referenced directly by their IDs
  > Please allow user with id 1101 to access service with id 1207 between 09:00-12:00.
- `context-sensitive`: entities are referenced by name and have to be resolved using the knowledge base
  > Please give me access to the Robot Arm Controller between 09:00-12:00.
- `interpretative`: the request is phrased indirectly, so the intended policy change additionally has to be inferred
  > I need to do experiments with the robot arm daily from 09:00 for three hours.

**Style** determines what surrounds the request:

- `concise`: the request only
- `long`: the request with an opening and a closing
- `cluttered`: the request with an opening, a closing, and an irrelevant distracting sentence

## Knowledge base

The knowledge base models a university network. It is split into 50 chunks, each describing one department or network segment with its subnet, devices, services, and users:

- **Chunks 0–4** contain all sources and destinations of the expected intents.
- **Chunks 5–49** are distractors. Adding them simulates larger organizations.

It was generated with GPT-4.1 in two steps: first a diverse list of departments, then the detailed entities of each department. See the paper for details.

Each chunk is stored in a file `knowledge_base/<NN>_<name>.json` with the following structure:

- `subnet`: `name`, `description`, `administrated_by`, `network_prefix`, `prefix_length`, and `devices`
  - `devices[]`: `id`, `ip`, `type`, `domains`, `services`, and optionally `owner`
    - `services[]`: `id`, `name`, `description`, `protocol`, `port`
- `users[]`: `id`, `name`, and `roles` (each with `name` and `description`)

IDs encode the chunk and the entity type: `chunk * 1000 + type * 100 + index`, where type is `1` for users, `2` for services, and `3` for devices. For example, `4205` is a service in chunk 4.

## Data format

### Requests

Each line of `policy_change_requests.jsonl` is one request. For example:

```json
{
  "case_id": 0,
  "requesting_user_id": 4102,
  "relevant_src_chunk": 4,
  "relevant_dest_chunk": 4,
  "difficulty": "contextless",
  "style": "concise",
  "text": "Please allow user with id 4105 to access service with id 4205.",
  "explanations": ["The request is to enable access from user with ID 4105 (source_id) to ..."],
  "expected_intent": {
    "source_id": 4105,
    "destination_id": 4205,
    "action": "allow",
    "source_device_ids": null,
    "expiry_date": null,
    "time_of_day": null
  }
}
```

| Field | Description |
| --- | --- |
| `case_id` | Index of the base case; shared by all 9 variants of that case |
| `requesting_user_id` | ID of the user who submits the request |
| `relevant_src_chunk` | Evaluation metadata: number of the chunk that contains the source |
| `relevant_dest_chunk` | Evaluation metadata: number of the chunk that contains the destination |
| `difficulty` | `contextless`, `context-sensitive`, or `interpretative` |
| `style` | `concise`, `long`, or `cluttered` |
| `text` | The natural-language request |
| `explanations` | Reference explanations of how the request maps to the expected intent. Can be used, e.g., for in-context examples for LLMs. |
| `expected_intent` | The ground truth, see below |

### Expected intent

| Field | Type | Description |
| --- | --- | --- |
| `source_id` | integer | ID of the user or service that the rule applies to |
| `destination_id` | integer | ID of the service being accessed |
| `action` | string | `allow` or `deny` |
| `source_device_ids` | list of integers or `null` | Devices the rule is restricted to; `null` if not specified |
| `expiry_date` | string or `null` | Expiry date as `YYYY-MM-DD`; `null` if not specified |
| `time_of_day` | string or `null` | Time window as `HH:MM-HH:MM`; `null` if not specified |

## Repository contents

| Path | Description |
| --- | --- |
| `policy_change_requests.jsonl` | The benchmark: 450 policy change requests with expected intents and explanations |
| `knowledge_base/` | 50 JSON files, one per chunk of the knowledge base |
| `policy_change_requests_input.json` | The 50 base cases from which the 450 requests are generated |
| `prepare_pcrs.py` | Script that generates the JSONL file from the base cases and the knowledge base |

## Citation

If you use NLACBench, please cite the paper:

```bibtex
@article{wessner2026natural,
  title   = {Natural Language Access Control (NLAC): From Help Desk Requests to Structured Policies},
  author  = {Wessner, Jonas and Meuser, Tobias and Schoffit, Janek and Eisermann, Dennis and Deger, Johannes and Scheuermann, Bj{\"o}rn and Kargl, Frank},
  journal = {arXiv preprint arXiv:2606.06726},
  year    = {2026}
}
```

## License

- The dataset (`knowledge_base/`, `policy_change_requests.jsonl`, `policy_change_requests_input.json`) is licensed under [CC BY 4.0](LICENSE).
- The code (`prepare_pcrs.py`) is licensed under the [MIT License](LICENSE-CODE).
