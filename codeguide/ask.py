"""Ask one question from the command line.

Run it with:  python -m codeguide.ask "your question"
"""

import sys

from codeguide.answer.generate import answer_question


def main():
    if len(sys.argv) != 2:
        sys.exit('Put your question in quotes: python -m codeguide.ask "your question"')

    result = answer_question(sys.argv[1])
    print(f"\n{result['answer']}\n")

    if result["answered"]:
        print("Sources:")
        for s in result["sources"]:
            print(f"  [{s['label']}] {s['file_path']} lines {s['start_line']}-{s['end_line']}")
    else:
        print(f"Why: {result['reason']}")
        print(f"What the LLM wrote (not checked): {result['llm_text'] or '(nothing)'}")


if __name__ == "__main__":
    main()
