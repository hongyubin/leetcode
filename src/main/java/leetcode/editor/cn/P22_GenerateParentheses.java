//数字 n 代表生成括号的对数，请你设计一个函数，用于能够生成所有可能的并且 有效的 括号组合。 
//
// 
//
// 示例 1： 
//
// 
//输入：n = 3
//输出：["((()))","(()())","(())()","()(())","()()()"]
// 
//
// 示例 2： 
//
// 
//输入：n = 1
//输出：["()"]
// 
//
// 
//
// 提示： 
//
// 
// 1 <= n <= 8 
// 
// Related Topics 字符串 动态规划 回溯 👍 2658 👎 0


package leetcode.editor.cn;

import java.util.ArrayList;
import java.util.List;

/**
 * 括号生成
 * @author hongyubin
 * @date 2022-05-24 22:47:48
 */
public class P22_GenerateParentheses{
	 public static void main(String[] args) {
	 	 //测试代码
	 	 Solution solution = new P22_GenerateParentheses().new Solution();
	 }
	 
//力扣代码
//leetcode submit region begin(Prohibit modification and deletion)
class Solution {
    public List<String> generateParenthesis(int n) {
		List<String> resoult = new ArrayList<String>();
    	gen(0,0,n,"",resoult);
    	return resoult;
    }

	private void gen( int left, int right ,int n, String s,List<String> resultList) {
    	//右括号不能大于左括号
    	if(left> n || right>left ){
    		return ;
		}
    	if(left == n&& left == right){
			resultList.add(s);
		}
		gen(left+1,right,n,s+"(",resultList);
		gen(left,right+1,n,s+")",resultList);
	}
}
//leetcode submit region end(Prohibit modification and deletion)

}
