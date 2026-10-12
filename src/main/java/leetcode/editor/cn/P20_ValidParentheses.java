//给定一个只包括 '('，')'，'{'，'}'，'['，']' 的字符串 s ，判断字符串是否有效。 
//
// 有效字符串需满足： 
//
// 
// 左括号必须用相同类型的右括号闭合。 
// 左括号必须以正确的顺序闭合。 
// 
//
// 
//
// 示例 1： 
//
// 
//输入：s = "()"
//输出：true
// 
//
// 示例 2： 
//
// 
//输入：s = "()[]{}"
//输出：true
// 
//
// 示例 3： 
//
// 
//输入：s = "(]"
//输出：false
// 
//
// 示例 4： 
//
// 
//输入：s = "([)]"
//输出：false
// 
//
// 示例 5： 
//
// 
//输入：s = "{[]}"
//输出：true 
//
// 
//
// 提示： 
//
// 
// 1 <= s.length <= 10⁴ 
// s 仅由括号 '()[]{}' 组成 
// 
// Related Topics 栈 字符串 👍 3239 👎 0


package leetcode.editor.cn;

import java.util.Deque;
import java.util.HashMap;
import java.util.LinkedList;
import java.util.Map;

/**
 * 有效的括号
 * @author hongyubin
 * @date 2022-05-11 23:05:32
 */
public class P20_ValidParentheses{
	 public static void main(String[] args) {
	 	//TODO
	 	 //测试代码
	 	 Solution solution = new P20_ValidParentheses().new Solution();
	 }
	 
//力扣代码
//leetcode submit region begin(Prohibit modification and deletion)
class Solution {

    public boolean isValid(String s) {
    	Map<Character,Character>  characterMap = new HashMap<Character,Character>(){{
			put(')', '(');
			put(']', '[');
			put('}', '{');
		}};
		char[] chars = s.toCharArray();
		Deque<Character> stack = new LinkedList();
		for (Character c : chars) {
			if(characterMap.containsKey(c)
					&&!stack.isEmpty()
					&&stack.peek().equals(characterMap.get(c))){
				stack.pop();
				continue;
			}
			stack.push(c);
		}

		return stack.isEmpty();
    }
}
//leetcode submit region end(Prohibit modification and deletion)

}
