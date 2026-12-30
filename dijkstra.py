# dijkstra.py
import heapq

def dijkstra(graph, start_node):
    """
    使用Dijkstra算法计算从起点到图中所有其他节点的最短路径。

    Args:
        graph (dict): 图的邻接表表示。格式: {'node': [('neighbor', weight), ...]}
        start_node (str): 起始节点的ID。

    Returns:
        tuple: (distances, predecessors)
            distances (dict): 从起点到每个节点的最短距离。
            predecessors (dict): 用于重建路径的前驱节点字典。
    """
    # 初始化距离字典，所有节点距离为无穷大，起点为0
    distances = {node: float('infinity') for node in graph}
    distances[start_node] = 0
    
    # 前驱节点字典，用于路径重建
    predecessors = {node: None for node in graph}
    
    # 优先队列，存储(距离, 节点)，用于选择下一个要访问的节点
    priority_queue = [(0, start_node)]
    
    while priority_queue:
        # 弹出当前距离最小的节点
        current_distance, current_node = heapq.heappop(priority_queue)
        
        # 如果这个节点的更短路径已经被找到，则跳过
        if current_distance > distances[current_node]:
            continue
            
        # 遍历当前节点的邻居
        for neighbor, weight in graph.get(current_node, []):
            distance = current_distance + weight
            
            # 如果找到了更短的路径
            if distance < distances[neighbor]:
                distances[neighbor] = distance
                predecessors[neighbor] = current_node
                heapq.heappush(priority_queue, (distance, neighbor))
                
    return distances, predecessors

def reconstruct_path(predecessors, start_node, end_node):
    """
    根据前驱节点字典重建从起点到终点的最短路径。

    Args:
        predecessors (dict): Dijkstra算法生成的前驱节点字典。
        start_node (str): 起始节点ID。
        end_node (str): 终点节点ID。

    Returns:
        list: 从起点到终点的节点ID列表，如果不存在路径则返回[]。
    """
    path = []
    current_node = end_node
    while current_node is not None:
        path.insert(0, current_node)
        if current_node == start_node:
            break
        current_node = predecessors[current_node]
    
    # 如果路径的起点不是我们期望的起点，说明路径不存在
    if path[0] == start_node:
        return path
    else:
        return []