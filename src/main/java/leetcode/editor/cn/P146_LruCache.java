//请你设计并实现一个满足 LRU (最近最少使用) 缓存 约束的数据结构。
//
// 实现 LRUCache 类：
//
//
//
//
// LRUCache(int capacity) 以 正整数 作为容量 capacity 初始化 LRU 缓存
// int get(int key) 如果关键字 key 存在于缓存中，则返回关键字的值，否则返回 -1 。
// void put(int key, int value) 如果关键字 key 已经存在，则变更其数据值 value ；如果不存在，则向缓存中插入该组
//key-value 。如果插入操作导致关键字数量超过 capacity ，则应该 逐出 最久未使用的关键字。
//
//
// 函数 get 和 put 必须以 O(1) 的平均时间复杂度运行。
//
//
//
//
//
// 示例：
//
//
//输入
//["LRUCache", "put", "put", "get", "put", "get", "put", "get", "get", "get"]
//[[2], [1, 1], [2, 2], [1], [3, 3], [2], [4, 4], [1], [3], [4]]
//输出
//[null, null, null, 1, null, -1, null, -1, 3, 4]
//
//解释
//LRUCache lRUCache = new LRUCache(2);
//lRUCache.put(1, 1); // 缓存是 {1=1}
//lRUCache.put(2, 2); // 缓存是 {1=1, 2=2}
//lRUCache.get(1);    // 返回 1
//lRUCache.put(3, 3); // 该操作会使得关键字 2 作废，缓存是 {1=1, 3=3}
//lRUCache.get(2);    // 返回 -1 (未找到)
//lRUCache.put(4, 4); // 该操作会使得关键字 1 作废，缓存是 {4=4, 3=3}
//lRUCache.get(1);    // 返回 -1 (未找到)
//lRUCache.get(3);    // 返回 3
//lRUCache.get(4);    // 返回 4
//
//
//
//
// 提示：
//
//
// 1 <= capacity <= 3000
// 0 <= key <= 10000
// 0 <= value <= 10⁵
// 最多调用 2 * 10⁵ 次 get 和 put
//
// Related Topics 设计 哈希表 链表 双向链表 👍 2156 👎 0


package leetcode.editor.cn;

import java.util.LinkedHashMap;

/**
 * LRU 缓存
 * @author hongyubin
 * @date 2022-05-05 21:33:23
 */
public class P146_LruCache{
	 public static void main(String[] args) {
	 	 //测试代码

	 }

//力扣代码
//leetcode submit region begin(Prohibit modification and deletion)
class LRUCache {
	     private int cap;
	     private LinkedHashMap<Integer, Integer> map = new LinkedHashMap();
    public LRUCache(int capacity) {
        this.cap = capacity;
    }

    public int get(int key) {
        if(!map.containsKey(key)){
            return -1;
        }
        //如果包含则将数据放在头部
        makeValToHead(key);
        return map.get(key);
    }

    public void put(int key, int value) {
        //存在则更新值并将数据放在头部
        if(map.containsKey(key)){
            map.put(key, value);
            makeValToHead(key);
            return;
        }
        //不存在则增加数据
        if(map.size() == cap){
            //如果超过容量则删除最后一个
            map.remove(map.keySet().iterator().next());
        }
        map.put(key,value);

    }
    //将数据放到头部（先取出然后删除，最后放到头部）
    private void makeValToHead(int key){
        Integer value = map.get(key);
        map.remove(key);
        map.put(key, value);
    }
}

/**
 * Your LRUCache object will be instantiated and called as such:
 * LRUCache obj = new LRUCache(capacity);
 * int param_1 = obj.get(key);
 * obj.put(key,value);
 */
//leetcode submit region end(Prohibit modification and deletion)

}
