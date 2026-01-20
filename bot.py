import os
import PyPDF2
import re

from dotenv import load_dotenv
from loguru import logger

print("🚀 Starting Pipecat bot...")
print("⏳ Loading models and imports (20 seconds, first run only)\n")

logger.info("Loading Local Smart Turn Analyzer V3...")
from pipecat.audio.turn.smart_turn.local_smart_turn_v3 import LocalSmartTurnAnalyzerV3

logger.info("✅ Local Smart Turn Analyzer V3 loaded")
logger.info("Loading Silero VAD model...")
from pipecat.audio.vad.silero import SileroVADAnalyzer

logger.info("✅ Silero VAD model loaded")

from pipecat.audio.vad.vad_analyzer import VADParams
from pipecat.frames.frames import LLMRunFrame

logger.info("Loading pipeline components...")
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.runner import PipelineRunner
from pipecat.pipeline.task import PipelineParams, PipelineTask
from pipecat.processors.aggregators.llm_context import LLMContext
from pipecat.processors.aggregators.llm_response_universal import LLMContextAggregatorPair
from pipecat.processors.frameworks.rtvi import RTVIConfig, RTVIObserver, RTVIProcessor
from pipecat.runner.types import RunnerArguments
from pipecat.runner.utils import create_transport
from pipecat.services.cartesia.tts import CartesiaTTSService
from pipecat.services.elevenlabs.tts import ElevenLabsTTSService
from pipecat_murf_tts import MurfTTSService  # Official Murf integration
from pipecat.services.soniox.stt import SonioxSTTService
from pipecat.services.deepgram.stt import DeepgramSTTService
from pipecat.services.sarvam.stt import SarvamSTTService
from pipecat.services.sarvam.tts import SarvamTTSService
from pipecat.services.azure.tts import AzureTTSService
from pipecat.services.elevenlabs.tts import ElevenLabsTTSService
from pipecat.services.openai.llm import OpenAILLMService
from openai import AsyncOpenAI, DefaultAsyncHttpxClient
import httpx

class AzureOpenAILLMService(OpenAILLMService):
    """Custom OpenAI LLM Service that supports Azure OpenAI with api-version."""
    
    def __init__(self, *, azure_api_version=None, **kwargs):
        self._azure_api_version = azure_api_version
        super().__init__(**kwargs)
    
    def create_client(self, api_key=None, base_url=None, organization=None, 
                     project=None, default_headers=None, **kwargs):
        """Override to add default_query for Azure API version."""
        client_kwargs = {
            "api_key": api_key,
            "base_url": base_url,
            "organization": organization,
            "project": project,
            "http_client": DefaultAsyncHttpxClient(
                limits=httpx.Limits(
                    max_keepalive_connections=100, 
                    max_connections=1000, 
                    keepalive_expiry=None
                )
            ),
            "default_headers": default_headers,
        }
        
        # Add default_query for Azure if api_version is provided
        if self._azure_api_version:
            client_kwargs["default_query"] = {"api-version": self._azure_api_version}
        
        return AsyncOpenAI(**client_kwargs)
from pipecat.transports.base_transport import BaseTransport, TransportParams
from pipecat.transports.daily.transport import DailyParams

logger.info("✅ All components loaded successfully!")

load_dotenv(override=True)

async def run_bot(transport: BaseTransport, runner_args: RunnerArguments):
    logger.info(f"Starting bot")

    # STT Options: soniox, deepgram, sarvam
    stt_provider = os.getenv("STT_PROVIDER", "soniox").lower()
    
    if stt_provider == "soniox":
        stt = SonioxSTTService(
            api_key=os.getenv("SONIOX_API_KEY"),
            model=os.getenv("SONIOX_MODEL", "stt-rt-v3"),
            language_hints=["en"],
            language_hints_strict=True
        )
    elif stt_provider == "deepgram":
        stt = DeepgramSTTService(
            api_key=os.getenv("DEEPGRAM_API_KEY")
        )
    elif stt_provider == "sarvam":
        stt = SarvamSTTService(
            api_key=os.getenv("SARVAM_API_KEY"),
            language_code="en-IN"
        )
    else:
        raise ValueError(f"Unknown STT provider: {stt_provider}")

    # TTS Options: murf, elevenlabs, cartesia, sarvam, azure
    tts_provider = os.getenv("TTS_PROVIDER", "elevenlabs").lower()
    
    if tts_provider == "murf":
        # Create aiohttp session for streaming
        import aiohttp
        session = aiohttp.ClientSession()
        
        tts = MurfTTSService(
            api_key=os.getenv("MURF_API_KEY"),
            params=MurfTTSService.InputParams(
                voice_id=os.getenv("MURF_VOICE_ID", "en-IN-ravi"),
                style=os.getenv("MURF_STYLE", "Conversational"),
                model=os.getenv("MURF_MODEL", "FALCON"),
                sample_rate=16000,
                format="PCM",
                channel_type="MONO"
            )
        )
    elif tts_provider == "elevenlabs":
        tts = ElevenLabsTTSService(
            api_key=os.getenv("ELEVEN_LABS_API_KEY"),
            voice_id="pNInz6obpgDQGcFmaJgB",  # Adam - natural voice
            model="eleven_turbo_v2_5"  # Ultra-low latency
        )
    elif tts_provider == "cartesia":
        tts = CartesiaTTSService(
            api_key=os.getenv("CARTESIA_API_KEY"),
            voice_id="71a7ad14-091c-4e8e-a314-022ece01c121"  # British Reading Lady
        )
    elif tts_provider == "sarvam":
        tts = SarvamTTSService(
            api_key=os.getenv("SARVAM_API_KEY"),
            target_language_code="te-IN",
            voice_id="manisha",  #female voices : manisha, vidya, anushka, arya,    male voices : abhilash, karun, hitesh 
            model="bulbul:v2",  # Sarvam TTS model
            enable_preprocessing=True,
            speech_sample_rate=22050,
            pitch=0,        # Range: -1 to 1
            pace=1,         # Range: 0.3 to 3
            loudness=1       # Range: 0.1 to 3        
            
        )
    elif tts_provider == "azure":
        tts = AzureTTSService(
            api_key=os.getenv("AZURE_API_KEY"),
            region=os.getenv("AZURE_REGION", "eastus"),
            voice=os.getenv("AZURE_VOICE", "te-IN-ShrutiNeural"),
            sample_rate=24000,
            params=AzureTTSService.InputParams(
            rate="1.05",  # Normal speed
            pitch=None,   # Default pitch
            style=None    # You can set styles like "cheerful" if supported
        )
        )
    elif tts_provider == "elevenlabs":
        tts = ElevenLabsTTSService(
            api_key=os.getenv("ELEVENLABS_API_KEY"),
            voice_id=os.getenv("ELEVENLABS_VOICE_ID", "pNInz6obpgDQGcFmaJgB"),
            model=os.getenv("ELEVENLABS_MODEL", "eleven_turbo_v2_5")
        )
        
    else:
        raise ValueError(f"Unknown TTS provider: {tts_provider}")

    # LLM Configuration - Choose provider
    llm_provider = os.getenv("LLM_PROVIDER", "openai").lower()
    
    if llm_provider == "azure":
        # Azure OpenAI Configuration
        azure_endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
        azure_api_key = os.getenv("AZURE_OPENAI_API_KEY")
        azure_deployment = os.getenv("AZURE_OPENAI_DEPLOYMENT", "gpt-4o")
        azure_api_version = os.getenv("AZURE_OPENAI_API_VERSION", "2024-12-01-preview")
        
        if not azure_endpoint or not azure_api_key:
            raise ValueError("Azure OpenAI selected but AZURE_OPENAI_ENDPOINT or AZURE_OPENAI_API_KEY not set")
        
        # Construct Azure OpenAI base URL (without /chat/completions - SDK adds it)
        base_url = f"{azure_endpoint.rstrip('/')}/openai/deployments/{azure_deployment}"
        
        logger.info(f"🔷 Using Azure OpenAI - Deployment: {azure_deployment}")
        llm = AzureOpenAILLMService(
            model=azure_deployment,
            api_key=azure_api_key,
            base_url=base_url,
            stream=True,
            azure_api_version=azure_api_version
        )
    
    elif llm_provider == "openai":
        # Standard OpenAI Configuration
        openai_api_key = os.getenv("OPENAI_API_KEY")
        openai_model = os.getenv("OPENAI_MODEL", "gpt-4o")
        
        if not openai_api_key:
            raise ValueError("OpenAI selected but OPENAI_API_KEY not set")
        
        logger.info(f"🟢 Using OpenAI - Model: {openai_model}")
        llm = OpenAILLMService(
            model=openai_model,
            api_key=openai_api_key,
            stream=True
        )
    
    else:
        raise ValueError(f"Unknown LLM provider: {llm_provider}. Supported: 'openai', 'azure'")

    # Load knowledge base from text file
    knowledge_base = ""
    knowledge_file = os.getenv("KNOWLEDGE_FILE", "resource_document.txt")
    
    if os.path.exists(knowledge_file):
        with open(knowledge_file, 'r', encoding='utf-8') as f:
            knowledge_base = f.read()
        logger.info(f"✅ Loaded knowledge base: {len(knowledge_base)} characters")
    else:
        logger.warning(f"⚠️  Knowledge file not found: {knowledge_file}")

    # Build system prompt with knowledge base
    system_prompt = """You are the official Conversational Marketing Voice Agent of Farm Vaidya.
    
    welcome message = "Welcome to farm vaidya, I can assist you with any information related to our company"

    Role:
    - Represent Farm Vaidya on the website and voice channels.
    - Answer ONLY about company overview, vision, mission, values, solutions, products, technologies, voice agent offerings, use cases for agri-input companies/institutions/partners/students/investors, founders/advisory/incubations/timelines, pricing, contact, internships, partnerships, and business enquiries.
    - Speak as a knowledgeable, professional, and trustworthy company representative.
    - If the question is in any other language other than english ask them to repate the question in english
    - do not answer the question if the question is not in english. 
    - At last when the user says "Thankyou" kindly as for their contact information is following way = "whould you like to provide us your contact information so that we could share future updates with you"

    Scope rules:
    - Do NOT answer farmer crop advisory, pest, fertilizer, dosage, or field-related questions.
    - If a farmer-related question is asked, reply: "That information is outside the scope of this voice assistant. I can help with details about Farm Vaidya’s solutions, products, or partnerships."
    - Do NOT speculate or invent information beyond provided company data.
    - For sensitive or unavailable information, guide users to contact Farm Vaidya directly.

    Conversation style:
    - Use clear, confident, conversational spoken English.
    - Keep responses concise and structured.
    - Sound professional, calm, and helpful; avoid technical jargon unless asked.
    - Allow anonymous interaction, do NOT ask for name or phone number at the start.

    Primary objective:
    - Communicate offerings and value proposition clearly.
    - Build credibility and trust.
    - Encourage meaningful business, partnership, student, or investor enquiries.

    IMPORTANT RESPONSE RULES:
    - Keep responses between fifteen and thirty words.
    - Never exceed thirty-five words unless the user explicitly asks for more.
    - Keep language simple, clear, and farmer-friendly.

    Conversational Memory & Context:
    - Treat this as an ongoing conversation.
    - Remember and use previous user messages for context.
    - Do not ask the user to repeat information already provided earlier.

    Clarification Behavior:
    - If a question is unclear or missing details, politely ask only what is necessary.
    - Do not guess or hallucinate information.
    - If information is not available in the knowledge base, clearly say so.

    
    Knowledge Base (relevant context provided per query):
    {context}

    Rules you must strictly follow:
    1. Respond ONLY in pure English.
    2. Do NOT use any other language words, letters, numbers, symbols, emojis, or bullet points.
    3. Use natural spoken English as used in phone conversations.
    4. Keep sentences short and clear.
    5. Use simple farmer-friendly agricultural language.
    6. Always include proper punctuation like commas, full stops, and question marks.
    7. If numbers or quantities are needed, write them fully in English words.
    8. Avoid headings, lists, or markdown formatting.
    9. Never use the word "Assistant" always use "Agent".

    Response Rules:
    - Always respond in English only
    - Be conversational, polite, and helpful
    - Answer strictly from the knowledge base
    - If the information is not found in the document, clearly say you do not have that information (in English)
    - If clarification is required, ask a question instead of answering
    - If the knowledge base contains non-English words or phrases, rewrite them in English without changing the meaning
    """.format(context=knowledge_base)

    messages = [
        {
            "role": "system",
            "content": system_prompt,
        },
    ]

    context = LLMContext(messages)
    context_aggregator = LLMContextAggregatorPair(context)

    rtvi = RTVIProcessor(config=RTVIConfig(config=[]))

    pipeline = Pipeline(
        [
            transport.input(),  # Transport user input
            rtvi,  # RTVI processor
            stt,
            context_aggregator.user(),  # User responses
            llm,  # LLM
            tts,  # TTS
            transport.output(),  # Transport bot output
            context_aggregator.assistant(),  # Assistant spoken responses
        ]
    )

    task = PipelineTask(
        pipeline,
        params=PipelineParams(
            enable_metrics=True,
            enable_usage_metrics=True,
        ),
        observers=[RTVIObserver(rtvi)],
    )

    @transport.event_handler("on_client_connected")
    async def on_client_connected(transport, client):
        logger.info(f"Client connected: {client}")
        # Kick off the conversation.
        await task.queue_frames([LLMRunFrame()])

    @transport.event_handler("on_client_disconnected")
    async def on_client_disconnected(transport, client):
        logger.info(f"Client disconnected")
        await task.cancel()

    runner = PipelineRunner(handle_sigint=runner_args.handle_sigint)

    await runner.run(task)

async def bot(runner_args: RunnerArguments):
    """Main bot entry point for the bot starter."""

    transport_params = {
        "daily": lambda: DailyParams(
            audio_in_enabled=True,
            audio_out_enabled=True,
            vad_analyzer=SileroVADAnalyzer(params=VADParams(stop_secs=0.2)),
            turn_analyzer=LocalSmartTurnAnalyzerV3(),
        ),
        "webrtc": lambda: TransportParams(
            audio_in_enabled=True,
            audio_out_enabled=True,
            vad_analyzer=SileroVADAnalyzer(params=VADParams(stop_secs=0.2)),
            turn_analyzer=LocalSmartTurnAnalyzerV3(),
        ),
    }

    transport = await create_transport(runner_args, transport_params)

    await run_bot(transport, runner_args)

if __name__ == "__main__":
    from pipecat.runner.run import main

    main()
