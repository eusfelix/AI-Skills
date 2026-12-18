ARG BASE=python:3.13-slim
FROM ${BASE} AS build
WORKDIR /work
COPY message.txt .
RUN --network=none python -I -B -c "from pathlib import Path; text = Path('message.txt').read_text(encoding='utf-8').strip(); Path('output').write_text(text.upper(), encoding='utf-8')"

FROM build AS test
RUN --network=none python -I -B -c "from pathlib import Path; assert Path('output').read_text(encoding='utf-8') == 'READY'"

FROM ${BASE} AS runtime
COPY --from=test --chown=65532:65532 /work/output /opt/result
USER 65532:65532
ENTRYPOINT ["python", "-I", "-B", "-c", "from pathlib import Path; import os; assert os.getuid() == 65532 and not Path('/work/message.txt').exists(); print(Path('/opt/result').read_text(encoding='utf-8'))"]
