from gradio_client import Client

client = Client("http://127.0.0.1:7788/")
result = client.predict(
		agent_type="custom",
		llm_provider="openai",
		llm_model_name="gpt-4o",
		llm_temperature=1,
		llm_base_url="",
		llm_api_key="",
		use_own_browser=True,
		keep_browser_open=False,
		headless=False,
		disable_security=True,
		window_w=1280,
		window_h=1100,
		save_recording_path="./tmp/record_videos",
		save_agent_history_path="./tmp/agent_history",
		save_trace_path="./tmp/traces",
		enable_recording=True,
		task="go to google.com and type 'OpenAI' click search and give me the first url",
		add_infos="Hello!!",
		max_steps=100,
		use_vision=True,
		max_actions_per_step=10,
		tool_call_in_content=True,
		api_name="/run_with_stream"
)
print(result)