import json
import pathlib

RESULTS = pathlib.Path(__file__).resolve().parent.parent / "results" / "js_hand_check.jsonl"
SHA = "c877910b2f931a18b2388446b97c5580aac5bf75"
CHECKS = [
    ("npm_ci_installed", "app/bot.js -> plex-api MIT", "app/bot.js line 4 requires plex-api; node_modules/plex-api/package.json license MIT", True),
    ("npm_ci_installed", "app/bot.js -> ytdl-core MIT", "app/bot.js line 6 requires ytdl-core; node_modules/ytdl-core/package.json license MIT", True),
    ("npm_ci_installed", "app/bot.js -> request Apache-2.0", "app/bot.js line 9 requires request; its package.json license Apache-2.0", True),
    ("npm_ci_installed", "app/bot.js -> xml2js MIT", "app/bot.js line 8 requires xml2js; its package.json license MIT", True),
    ("npm_ci_installed", "app/bot.js -> node-fetch MIT", "app/bot.js line 10 requires node-fetch; its package.json license MIT", True),
    ("npm_ci_installed", "app/bot.js -> @discordjs/voice Apache-2.0", "app/bot.js line 21 requires @discordjs/voice; its package.json license Apache-2.0", True),
    ("npm_ci_installed", "app/utils.js -> discord.js Apache-2.0", "app/utils.js requires discord.js; its package.json license Apache-2.0", True),
    ("npm_ci_installed", "commands/youtube.js -> ytdl-core MIT", "commands/youtube.js uses ytdl-core; package.json license MIT", True),
    ("npm_ci_installed", "package.json -> ffmpeg-static CONFLICT", "node_modules/ffmpeg-static/package.json line 42 says GPL-3.0-or-later, its LICENSE file is the wrapper's BSD-style text, so CONFLICT is the correct output of the shared rule", True),
    ("npm_ci_installed", "no app file imports ffmpeg-static", "grep for ffmpeg-static in the repo's own .js files finds nothing, package.json line 17 declares it", True),
    ("npm_ci_installed", "4 unresolved dynamic requires", "app/bot.js line 22, lang/en.js, commands/index.js and commands/playlist.js/index.js build the path from variables: 4 found by grep", True),
    ("lockfile_only", "package.json -> ffmpeg-static GPL-3.0-or-later", "package-lock.json entry node_modules/ffmpeg-static has license GPL-3.0-or-later", True),
    ("lockfile_only", "249 edges NONE from lockfile", "package-lock.json has 2 licence fields: the root project and ffmpeg-static, so every other package has no licence data", True),
]


def main():
    with RESULTS.open("a") as f:
        for variant, edge, evidence, correct in CHECKS:
            f.write(json.dumps({"repo": "Plex-Discord-Bot_V2", "sha": SHA, "variant": variant, "edge": edge,
                                "evidence": evidence, "correct": correct}) + "\n")


if __name__ == "__main__":
    main()
