import json
import os
import urllib.request
from pathlib import Path
from datetime import date, timedelta
from html import escape

USERNAME = "dhayveed"
OUTPUT = Path("dist")
OUTPUT.mkdir(exist_ok=True)

QUERY = """
query($username: String!) {
  user(login: $username) {
    repositories(privacy: PUBLIC) {
      totalCount
    }
    pullRequests {
      totalCount
    }
    mergedPRs: pullRequests(states: MERGED) {
      totalCount
    }
    issues {
      totalCount
    }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestReviewContributions
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
          }
        }
      }
    }
  }
}
"""

request = urllib.request.Request(
    "https://api.github.com/graphql",
    data=json.dumps({
        "query": QUERY,
        "variables": {"username": USERNAME}
    }).encode(),
    headers={
        "Authorization": f"Bearer {os.environ['GH_TOKEN']}",
        "Content-Type": "application/json",
        "User-Agent": "dhayveed-profile"
    }
)

with urllib.request.urlopen(request, timeout=30) as response:
    result = json.load(response)

if result.get("errors"):
    raise RuntimeError(result["errors"])

user = result["data"]["user"]
collection = user["contributionsCollection"]
calendar = collection["contributionCalendar"]

days = {
    date.fromisoformat(day["date"]): day["contributionCount"]
    for week in calendar["weeks"]
    for day in week["contributionDays"]
}

today = date.today()

active_days = sum(
    count > 0
    for day, count in days.items()
    if day <= today
)

current_streak = 0
longest_streak = 0
running_streak = 0
previous_day = None

for day in sorted(days):
    if day > today:
        continue

    if days[day] > 0:
        if previous_day == day - timedelta(days=1):
            running_streak += 1
        else:
            running_streak = 1

        longest_streak = max(longest_streak, running_streak)
    else:
        running_streak = 0

    previous_day = day

day = today

if days.get(day, 0) == 0:
    day -= timedelta(days=1)

while days.get(day, 0) > 0:
    current_streak += 1
    day -= timedelta(days=1)


def create_card(filename, title, subtitle, metrics):
    rows = ""

    for index, (label, value) in enumerate(metrics):
        y = 51 + index * 23

        rows += f"""
        <text x="20" y="{y}" fill="#CBD5E1"
              font-size="12">{escape(str(label))}</text>

        <text x="400" y="{y}" fill="#FFFFFF"
              font-size="13" font-weight="600"
              text-anchor="end">{escape(str(value))}</text>
        """

    svg = f"""
    <svg xmlns="http://www.w3.org/2000/svg"
         width="420" height="190"
         viewBox="0 0 420 190">

      <rect width="420" height="190"
            rx="6" fill="#000000"/>

      <g font-family="Arial, sans-serif">

        <text x="20" y="25" fill="#FFFFFF"
              font-size="15" font-weight="600">
          {escape(title)}
        </text>

        {rows}

      </g>
    </svg>
    """

    (OUTPUT / filename).write_text(
        svg.strip(),
        encoding="utf-8"
    )


create_card(
    "stats.svg",
    "GitHub Activity",
    "Repositories, contributions and pull requests",
    [
        ("Public repositories", user["repositories"]["totalCount"]),
        ("Pull requests", user["pullRequests"]["totalCount"]),
        ("Merged pull requests", user["mergedPRs"]["totalCount"]),
        ("Issues opened", user["issues"]["totalCount"]),
        ("Commit contributions (1y)", collection["totalCommitContributions"]),
        ("PR reviews (1y)", collection["totalPullRequestReviewContributions"]),
    ]
)

streak_svg = f"""
<svg xmlns="http://www.w3.org/2000/svg"
     width="420" height="190"
     viewBox="0 0 420 190">

  <style>
    text {{
      font-family: Arial, sans-serif;
    }}


  </style>

  <rect width="420" height="190"
        rx="6" fill="#000000"/>

  <!-- Total contributions -->
  <text x="70" y="87" text-anchor="middle"
        font-size="26" font-weight="600" fill="#FFFFFF">
    {calendar["totalContributions"]}
  </text>

  <text x="70" y="111" text-anchor="middle"
        font-size="11" fill="#CBD5E1">
    Total contributions
  </text>

  <!-- Separators -->
  <path d="M140 48 V142 M280 48 V142"
        stroke="#21262D" stroke-width="1"/>

  <!-- Current streak -->
  <circle cx="210" cy="83" r="37"
          fill="none" stroke="#F97316"
          stroke-width="2.5"/>

  <rect x="196" y="33" width="28" height="23"
        fill="#000000"/>

  <g>
  <animateTransform
    attributeName="transform"
    type="rotate"
    values="0 210 53;-7 210 53;3 210 53;-4 210 53;0 210 53"
    keyTimes="0;0.25;0.5;0.75;1"
    dur="1.2s"
    repeatCount="indefinite"/>
    <path fill="#F97316"
          d="M210 27
             C211 36 220 38 220 46
             A10 10 0 0 1 200 46
             C200 40 205 37 205 33
             C208 35 209 38 209 40
             C213 35 211 30 210 27 Z"/>

    <path fill="#FCD34D"
          d="M210 41
             C216 47 215 53 210 53
             C205 53 204 47 210 41 Z"/>
  </g>

  <text x="210" y="92" text-anchor="middle"
        font-size="28" font-weight="600" fill="#FFFFFF">
    {current_streak}
  </text>

  <text x="210" y="140" text-anchor="middle"
        font-size="12" font-weight="600" fill="#F97316">
    Current streak
  </text>

  <!-- Longest streak -->
  <text x="350" y="87" text-anchor="middle"
        font-size="26" font-weight="600" fill="#FFFFFF">
    {longest_streak}
  </text>

  <text x="350" y="111" text-anchor="middle"
        font-size="11" fill="#CBD5E1">
    Longest streak
  </text>

  <text x="210" y="173" text-anchor="middle"
        font-size="10" fill="#8B949E">
    Past year
  </text>

</svg>
"""

(OUTPUT / "streak.svg").write_text(
    streak_svg.strip(),
    encoding="utf-8"
)

print("Statistics cards generated successfully.")
