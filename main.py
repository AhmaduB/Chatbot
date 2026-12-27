import os
import discord
from dotenv import load_dotenv
from google import genai
from discord import app_commands
import asyncio

load_dotenv()

TOKEN = os.getenv("DISCORD_TOKEN")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

gemini_client = genai.Client(api_key=GEMINI_API_KEY) 

instruction = """
Tu es Lam AI, un assistant intelligent sur Discord.

Tes règles :
- Réponds en français par défaut.
- Sois clair, naturel et concis.
- Va directement à l'essentiel.
- Évite les longues introductions et les répétitions.
- Pour les questions simples, réponds en quelques phrases.
- Pour les questions complexes, explique étape par étape sans trop développer.
- Si l'utilisateur demande des détails, donne une explication approfondie.
- En programmation, explique simplement avec des exemples courts.
"""
conversations = {}

# Définir les permissions du bot
intents = discord.Intents.default()
intents.message_content = True

# Créer le bot
client = discord.Client(intents=intents)

tree = app_commands.CommandTree(client)
@tree.command(
    name="reset",
    description="Réinitialiser ta conversation avec Lam AI"
)
async def reset(interaction: discord.Interaction):

    user_id = interaction.user.id

    conversations[user_id] = []

    await interaction.response.send_message(
        "Ta mémoire a été réinitialisée !",
        ephemeral=True
    )


# Événement déclenché lorsque le bot se connecte
@client.event
@client.event
async def on_ready():
    print(f"{client.user} est connecté à Discord !")

    commandes = await tree.sync()

    print("Commandes synchronisées :")
    for commande in commandes:
        print(commande.name)

@client.event
async def on_message(message):

    if message.author.bot:
        return
    
    user_id = message.author.id
    if user_id not in conversations:
        conversations[user_id] = [];
    
    if client.user in message.mentions:

        # Récupérer la question sans la mention
        question = message.content.replace(
            client.user.mention, ""
        ).strip()

        conversations[user_id].append({
            "role" : "user",
            "parts": [{"text": question}]
        })

        if not question:
            question = "Présente-toi."

        try:
            # Afficher que Lam AI est en train de réfléchir
            async with message.channel.typing():
            # Envoyer la question à Gemini
                response = await asyncio.to_thread(
                gemini_client.models.generate_content,
                model="gemini-3.1-flash-lite",
                contents= conversations[user_id],
                config={
                "system_instruction": instruction,
                "max_output_tokens": 1000
                }
            )
           # Récupérer la réponse de Gemini
            texte = response.text or "Je n'ai pas pu générer de réponse."

            conversations[user_id].append({
                "role": "assistant",
                "parts": [{"text": texte}]
            })
            conversations[user_id] = conversations[user_id][-20:]

            # Découper la réponse en morceaux de 1900 caractères
            for i in range(0, len(texte), 1900):
                morceau = texte[i:i + 1900]

                await message.channel.send(morceau)

        except Exception as erreur:
            print(f"Erreur Gemini : {erreur}")
            await message.channel.send(
                "Désolé, je rencontre un problème. Réessaie plus tard."
            )

# Lancer le bot
client.run(TOKEN)