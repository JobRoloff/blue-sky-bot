## Getting started

cd into the repo root

create and activate the virtual environment

```bash
python -m venv .venv
source .venv/bin/activate
```

install requirements

```bash
pip install -r requirements.txt
```

add your openai api key 

```bash
export OPENAI_API_KEY="your-api-key"
// to view the key, echo $OPENAI_API_KEY
```

run the program via cli

```bash
python main.py -u "bluesky profile url"
```

example

python main.py -u "https://bsky.app/profile/did:plc:db645kt5coo7teuoxdjhq34x"