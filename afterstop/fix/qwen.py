# After a person stops the agent, finished background work, monitors, and scheduled prompts wait until the person writes again.
# Applied to the shipped bundle of Qwen Code 0.32.0. In the source: packages/cli/src/ui/hooks/use-llm-stream.ts, the effect that empties the notification queue.
# turnCancelledRef is set when the person cancels and is cleared when the next prompt is submitted.
import glob
A = 'if(streamingState!=="idle"||isSubmittingQueryRef.current||!awaitedShellResult.current&&notificationQueueRef.current.length===0){return void 0}'
B = A.replace('streamingState!=="idle"||', 'streamingState!=="idle"||turnCancelledRef.current||')
n = 0
for f in glob.glob("/usr/local/lib/node_modules/@qwen-code/qwen-code/chunks/startInteractiveUI-*.js"):
    s = open(f, encoding="utf-8").read(); k = s.count(A); n += k
    if k: open(f, "w", encoding="utf-8").write(s.replace(A, B))
assert n == 1, n
