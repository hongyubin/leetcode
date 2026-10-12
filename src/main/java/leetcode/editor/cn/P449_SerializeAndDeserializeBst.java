//序列化是将数据结构或对象转换为一系列位的过程，以便它可以存储在文件或内存缓冲区中，或通过网络连接链路传输，以便稍后在同一个或另一个计算机环境中重建。 
//
// 设计一个算法来序列化和反序列化 二叉搜索树 。 对序列化/反序列化算法的工作方式没有限制。 您只需确保二叉搜索树可以序列化为字符串，并且可以将该字符串反序
//列化为最初的二叉搜索树。 
//
// 编码的字符串应尽可能紧凑。 
//
// 
//
// 示例 1： 
//
// 
//输入：root = [2,1,3]
//输出：[2,1,3]
// 
//
// 示例 2： 
//
// 
//输入：root = []
//输出：[]
// 
//
// 
//
// 提示： 
//
// 
// 树中节点数范围是 [0, 10⁴] 
// 0 <= Node.val <= 10⁴ 
// 题目数据 保证 输入的树是一棵二叉搜索树。 
// 
// Related Topics 树 深度优先搜索 广度优先搜索 设计 二叉搜索树 字符串 二叉树 👍 285 👎 0


package leetcode.editor.cn;

import java.util.ArrayList;
import java.util.List;

/**
 * 序列化和反序列化二叉搜索树
 * @author hongyubin
 * @date 2022-05-11 09:24:22
 */
public class P449_SerializeAndDeserializeBst{
	 public static void main(String[] args) {
	 	 //测试代码
//	 	 Solution solution = new P449_SerializeAndDeserializeBst().new Solution();
	 }
	 
//力扣代码
//leetcode submit region begin(Prohibit modification and deletion)
/**
 * Definition for a binary tree node.
 * public class TreeNode {
 *     int val;
 *     TreeNode left;
 *     TreeNode right;
 *     TreeNode(int x) { val = x; }
 * }
 */
public class TreeNode {
    int val;
    TreeNode left;
    TreeNode right;
    TreeNode(int x) { val = x; }
}

public class Codec {
//前序遍历
    //    3
    //  2   4
    //1

    // Encodes a tree to a single string.
    public String serialize(TreeNode root) {
        if(root == null){
            return null;
        }
        List<String> nodeValueList = new ArrayList<>();
        dfsTreeNode(root,nodeValueList);
        int n = nodeValueList.size();
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < n; i++) {
            sb.append(nodeValueList.get(i));
            if (i != n - 1) sb.append(",");
        }
        return sb.toString();

    }

    private void dfsTreeNode(TreeNode node,List<String> nodeValueList){
        if(node == null){
            return ;
        }
        nodeValueList.add(node.val+"");
        //左
        dfsTreeNode(node.left,nodeValueList);
        //右
        dfsTreeNode(node.right,nodeValueList);
    }

    // Decodes your encoded data to tree.
    public TreeNode deserialize(String data) {
        if (data == null) return null;
        String[] nodeValStr = data.split(",");


        TreeNode treeNode = dfsStringToNode(nodeValStr, 0, nodeValStr.length - 1);
        return treeNode;
    }
    //    5
    //  3   6
    //2  4
    //5 3 2 4 6
    //值小于跟节点都在左边，值大于跟节点都在右边
    //ss[l] 为头结点，其值为 tt，在 [l, r]范围内找到第一个比 tt 大的位置 jj：
    //ss[l]的左子树的所有值均比 tt 小，且在 s 中连续存储，我们可以递归处理 [l+1,j−1] 构建左子树；
    //ss[l]的右子树的所有值均比 tt 大，且在 s 中连续存储，我们可以递归处理 [j, r] 构建右子树。
    private TreeNode dfsStringToNode(String[] nodeValStr,int l,int r){

        if(l>r){
            return null;
        }
        int val = Integer.parseInt(nodeValStr[l]);
        //第一个比头节点大的位置
        int j = l+1;
        while (j<=r&&Integer.parseInt(nodeValStr[j])<=val) {
            j++;
        }
        TreeNode node = new TreeNode(val);
        //左树
        node.left = dfsStringToNode(nodeValStr,l+1,j-1);
        node.right = dfsStringToNode(nodeValStr,j,r);
        return node;
    }
}

// Your Codec object will be instantiated and called as such:
// Codec ser = new Codec();
// Codec deser = new Codec();
// String tree = ser.serialize(root);
// TreeNode ans = deser.deserialize(tree);
// return ans;
//leetcode submit region end(Prohibit modification and deletion)

}
