//设计一个算法，找出二叉搜索树中指定节点的“下一个”节点（也即中序后继）。 
//
// 如果指定节点没有对应的“下一个”节点，则返回null。 
//
// 示例 1: 
//
// 输入: root = [2,1,3], p = 1
//
//  2
// / \
//1   3
//
//输出: 2 
//
// 示例 2: 
//
// 输入: root = [5,3,6,2,4,null,null,1], p = 6
//
//      5
//     / \
//    3   6
//   / \
//  2   4
// /   
//1
//
//输出: null 
// Related Topics 树 深度优先搜索 二叉搜索树 二叉树 👍 123 👎 0


package leetcode.editor.cn;

/**
 * 后继者
 * @author hongyubin
 * @date 2022-05-16 10:45:56
 */
public class PMST0406_SuccessorLcci{
	 public static void main(String[] args) {
	 	 //测试代码
	 	 Solution solution = new PMST0406_SuccessorLcci().new Solution();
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
class Solution {
    public TreeNode inorderSuccessor(TreeNode root, TreeNode p) {



    	TreeNode result = null;
		while (root != null){
			if(root.val > p.val){
				result =root;
				root = root.left;
			}else{
				root = root.right;
			}
		}
    	return result;
    }
}
//leetcode submit region end(Prohibit modification and deletion)

}
