//给定一个仅包含数字 2-9 的字符串，返回所有它能表示的字母组合。答案可以按 任意顺序 返回。 
//
// 给出数字到字母的映射如下（与电话按键相同）。注意 1 不对应任何字母。 
//
// 
//
// 
//
// 示例 1： 
//
// 
//输入：digits = "23"
//输出：["ad","ae","af","bd","be","bf","cd","ce","cf"]
// 
//
// 示例 2： 
//
// 
//输入：digits = ""
//输出：[]
// 
//
// 示例 3： 
//
// 
//输入：digits = "2"
//输出：["a","b","c"]
// 
//
// 
//
// 提示： 
//
// 
// 0 <= digits.length <= 4 
// digits[i] 是范围 ['2', '9'] 的一个数字。 
// 
// Related Topics 哈希表 字符串 回溯 👍 1921 👎 0


package leetcode.editor.cn;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * 电话号码的字母组合
 * @author hongyubin
 * @date 2022-05-31 14:48:17
 */
public class P17_LetterCombinationsOfAPhoneNumber{
	 public static void main(String[] args) {
	 	 //测试代码
	 	 Solution solution = new P17_LetterCombinationsOfAPhoneNumber().new Solution();
		 solution.letterCombinations("23");
	 }
	 
//力扣代码
//leetcode submit region begin(Prohibit modification and deletion)
class Solution {
    public List<String> letterCombinations(String digits) {
    	if("".equals(digits) ){
    		return new ArrayList<>();
		}
		Map<Character,String> dightLetterMap = new HashMap<Character, String>();
		dightLetterMap.put('2',"abc");
		dightLetterMap.put('3',"def");
		dightLetterMap.put('4',"ghi");
		dightLetterMap.put('5',"jkl");
		dightLetterMap.put('6',"mno");
		dightLetterMap.put('7',"pqrs");
		dightLetterMap.put('8',"tuv");
		dightLetterMap.put('9',"wxyz");
		List<String> result = new ArrayList<String>();
		letterCombine(digits.toCharArray(),"",0,result,dightLetterMap);
		return result;
	}
	private void letterCombine(char[] chars,String result,int index,List<String> resultList,Map<Character,String> dightLetterMap){
    	//递归终止
    	if(chars.length == index){
			resultList.add(result);
			return;
		}
    	//添加对应的数字对应的字符
		String letterChars = dightLetterMap.get(chars[index]);
		for (int i = 0; i < letterChars.toCharArray().length; i++) {
			letterCombine(chars,result+letterChars.charAt(i),index+1,resultList,dightLetterMap);
		}

	}
}
//leetcode submit region end(Prohibit modification and deletion)

}
