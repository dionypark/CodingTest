n, m, start = map(int, input().split())

graph = []
for i in range(n + 1):
    graph.append([])

for i in range(m):
    a, b = map(int, input().split())
    graph[a].append(b)
    graph[b].append(a)

for i in range(n + 1):
    graph[i].sort(reverse=True)

result = [0] * (n + 1)
count = 0
stack = [start]

while stack:
    now = stack.pop()

    if result[now] != 0:
        continue

    count += 1
    result[now] = count

    for next_node in graph[now]:
        if result[next_node] == 0:
            stack.append(next_node)

for i in range(1, n + 1):
    print(result[i])