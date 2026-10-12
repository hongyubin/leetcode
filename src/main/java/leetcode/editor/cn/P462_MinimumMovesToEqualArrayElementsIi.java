//给你一个长度为 n 的整数数组 nums ，返回使所有数组元素相等需要的最少移动数。 
//
// 在一步操作中，你可以使数组中的一个元素加 1 或者减 1 。 
//
// 
//
// 示例 1： 
//
// 
//输入：nums = [1,2,3]
//输出：2
//解释：
//只需要两步操作（每步操作指南使一个元素加 1 或减 1）：
//[1,2,3]  =>  [2,2,3]  =>  [2,2,2]
// 
//
// 示例 2： 
//
// 
//输入：nums = [1,10,2,9]
//输出：16
// 
//
// 
//
// 提示： 
//
// 
// n == nums.length 
// 1 <= nums.length <= 10⁵ 
// -10⁹ <= nums[i] <= 10⁹ 
// 
// Related Topics 数组 数学 排序 👍 179 👎 0


package leetcode.editor.cn;

import java.util.Arrays;

/**
 * 最少移动次数使数组元素相等 II
 * @author hongyubin
 * @date 2022-05-19 09:01:37
 */
public class P462_MinimumMovesToEqualArrayElementsIi{
	 public static void main(String[] args) {
	 	 //测试代码
	 	 Solution solution = new P462_MinimumMovesToEqualArrayElementsIi().new Solution();
	 }
	 
//力扣代码
//leetcode submit region begin(Prohibit modification and deletion)
class Solution {
    public int minMoves2(int[] nums) {
		Arrays.sort(nums);
		int n = nums.length, t = nums[(n - 1) / 2], ans = 0;
		for (int i : nums) ans += Math.abs(t - i);
		return ans;

	    }
}
//leetcode submit region end(Prohibit modification and deletion)

}
