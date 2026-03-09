import discord
from discord.ext import commands
from discord.ui import View, Button
import json
import os
import random
import datetime
from dotenv import load_dotenv

# -----------------------
# 토큰
# -----------------------
load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")

# -----------------------
# 디스코드 설정
# -----------------------
intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix="!", intents=intents)

# -----------------------
# 데이터 파일
# -----------------------
DATA_FILE = "data.json"

if not os.path.exists(DATA_FILE):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump({}, f)

with open(DATA_FILE, "r", encoding="utf-8") as f:
    data = json.load(f)

def save_data():
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

# -----------------------
# 유저 데이터
# -----------------------
def get_user(user_id):

    user_id = str(user_id)

    if user_id not in data:
        data[user_id] = {
            "money": 1000,
            "last_attendance": ""
        }

    return data[user_id]

# -----------------------
# 봇 시작
# -----------------------
@bot.event
async def on_ready():
    print(f"{bot.user} 로그인 완료")

# -----------------------
# 도움
# -----------------------
@bot.command(aliases=["명령어"])
async def 도움(ctx):

    msg = """
🎰 도박봇 명령어

!돈 / !잔액
!출석 / !체크
!도박 금액
!도박 올인
!송금 @유저 금액
!랭킹 / !랭크
"""

    await ctx.send(msg)

# -----------------------
# 돈 확인
# -----------------------
@bot.command(aliases=["잔액"])
async def 돈(ctx):

    user = get_user(ctx.author.id)

    await ctx.send(f"💰 {ctx.author.display_name}님의 돈 : {user['money']}원")

# -----------------------
# 출석
# -----------------------
@bot.command(aliases=["체크"])
async def 출석(ctx):

    user = get_user(ctx.author.id)

    today = str(datetime.date.today())

    if user["last_attendance"] == today:
        await ctx.send("❌ 오늘은 이미 출석했습니다.")
        return

    user["last_attendance"] = today
    user["money"] += 500

    save_data()

    await ctx.send(f"✅ 출석 완료! 현재 돈 : {user['money']}원")

# -----------------------
# 송금
# -----------------------
@bot.command(aliases=["보내기"])
async def 송금(ctx, member: discord.Member, money:int):

    sender = get_user(ctx.author.id)
    receiver = get_user(member.id)

    if sender["money"] < money:
        await ctx.send("❌ 돈 부족")
        return

    sender["money"] -= money
    receiver["money"] += money

    save_data()

    await ctx.send(f"💸 {member.display_name}에게 {money}원 송금")

# -----------------------
# 도박 버튼
# -----------------------
class GambleView(View):

    def __init__(self, ctx, money, win_rate):
        super().__init__(timeout=20)
        self.ctx = ctx
        self.money = money
        self.win_rate = win_rate

    @discord.ui.button(label="결과 확인", style=discord.ButtonStyle.green)
    async def result(self, interaction: discord.Interaction, button: Button):

        if interaction.user.id != self.ctx.author.id:
            await interaction.response.send_message("본인만 가능", ephemeral=True)
            return

        user = get_user(self.ctx.author.id)

        roll = random.randint(1,100)

        if roll <= self.win_rate:
            user["money"] += self.money
            msg = f"🎉 승리! {self.money}원 획득"
        else:
            user["money"] -= self.money
            msg = f"💀 패배 {self.money}원 잃음"

        save_data()

        await interaction.response.edit_message(
            content=f"""
🎰 도박 결과

승리 확률 : {self.win_rate}%
결과 숫자 : {roll}

{msg}

현재 돈 : {user['money']}원
""",
            view=None
        )

# -----------------------
# 도박
# -----------------------
@bot.command(aliases=["배팅"])
@commands.cooldown(1, 3, commands.BucketType.user)
async def 도박(ctx, amount):

    user = get_user(ctx.author.id)

    # 올인
    if amount == "올인":
        money = user["money"]
    else:
        money = int(amount)

    if user["money"] < money or money <= 0:
        await ctx.send("❌ 돈 부족")
        return

    win_rate = random.randint(0,100)

    view = GambleView(ctx, money, win_rate)

    await ctx.send(
        f"🎰 승리 확률 : {win_rate}%\n버튼을 눌러 결과 확인",
        view=view
    )

# -----------------------
# 랭킹
# -----------------------
@bot.command(aliases=["랭크"])
async def 랭킹(ctx):

    sorted_users = sorted(data.items(), key=lambda x: x[1]["money"], reverse=True)

    text = ""
    my_rank = None

    for i, (user_id, user_data) in enumerate(sorted_users, start=1):

        member = ctx.guild.get_member(int(user_id))

        if member:
            name = member.display_name
        else:
            name = "알수없음"

        if i <= 5:
            text += f"{i}위 - {name} 💰 {user_data['money']}원\n"

        if int(user_id) == ctx.author.id:
            my_rank = i
            my_money = user_data["money"]

    text += f"\n📍 {ctx.author.display_name}님의 순위 : {my_rank}위 💰 {my_money}원"

    await ctx.send(f"🏆 서버 돈 랭킹\n\n{text}")

# -----------------------
# 실행
# -----------------------
bot.run(TOKEN)
