#!/usr/bin/env python3
import os
import tempfile
from openai import OpenAI
from okareo import Okareo
from okareo.model_under_test import CustomModel, ModelInvocation
from okareo_api_client.models.test_run_type import TestRunType
OKAREO_API_KEY = os.environ['OKAREO_API_KEY']
OPENAI_API_KEY = os.environ['OPENAI_API_KEY']
try:
    OKAREO_RUN_ID = os.environ["BUILD_ID"]
except:
    OKAREO_RUN_ID = "local"

okareo = Okareo(OKAREO_API_KEY)
openai_client = OpenAI(api_key=OPENAI_API_KEY)

SUMMARIZATION_CONTEXT_TEMPLATE = """
You will be provided with text.
Summarize the text in 1 simple sentence.
"""


# The model under test. Okareo calls invoke once for each Scenario row.
# Your code calls OpenAI with your own key and returns the summary.
class SummarizationModel(CustomModel):
    def invoke(self, input_value):
        messages = [
            {"role": "system", "content": SUMMARIZATION_CONTEXT_TEMPLATE},
            {"role": "user", "content": input_value},
        ]
        response = openai_client.chat.completions.create(
            model="gpt-3.5-turbo",
            temperature=0,
            messages=messages,
        )
        summary = response.choices[0].message.content
        return ModelInvocation(
            model_prediction=summary,
            model_input=input_value,
            model_output_metadata=response.model_dump(),
        )


# Evaluate the scenario and model combination and then get a link to the results on Okareo
mut_name = f"OpenAI Summarization Model - {OKAREO_RUN_ID}"
eval_name = f"Summarization Run - {OKAREO_RUN_ID}"
# Register the model to use in the test run
model_under_test = okareo.register_model(
    name=mut_name,
    model=SummarizationModel(name=mut_name),
)
# Create a scenario to evaluate the model with
# Get jsonl file from Okareo's SDK repo
webbizz_articles = os.popen('curl https://raw.githubusercontent.com/okareo-ai/okareo-python-sdk/main/examples/webbizz_10_articles.jsonl').read()
temp_dir = tempfile.gettempdir()
file_path = os.path.join(temp_dir, "webbizz_10_articles.jsonl")
with open(file_path, "w+") as file:
    lines = webbizz_articles.split('\n')
    # Use the first 3 json objects to make a scenario set with 3 scenarios
    for i in range(3):
        file.write(f"{lines[i]}\n")
scenario = okareo.upload_scenario_set(file_path=file_path, scenario_name="Webbizz Articles Scenario15")
# make sure to clean up tmp file
os.remove(file_path)
# Run the evaluation
evaluation = model_under_test.run_test(
    name=eval_name,
    scenario=scenario,
    test_run_type=TestRunType.NL_GENERATION,
    calculate_metrics=True,
    checks=['coherence_summary', 'consistency_summary', 'fluency_summary', 'relevance_summary']
)
print(f"See results in Okareo: {evaluation.app_link}")
