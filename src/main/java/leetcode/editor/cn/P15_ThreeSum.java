//给你一个包含 n 个整数的数组 nums，判断 nums 中是否存在三个元素 a，b，c ，使得 a + b + c = 0 ？请你找出所有和为 0 且不重
//复的三元组。 
//
// 注意：答案中不可以包含重复的三元组。 
//
// 
//
// 示例 1： 
//
// 
//输入：nums = [-1,0,1,2,-1,-4]
//输出：[[-1,-1,2],[-1,0,1]]
// 
//
// 示例 2： 
//
// 
//输入：nums = []
//输出：[]
// 
//
// 示例 3： 
//
// 
//输入：nums = [0]
//输出：[]
// 
//
// 
//
// 提示： 
//
// 
// 0 <= nums.length <= 3000 
// -10⁵ <= nums[i] <= 10⁵ 
// 
// Related Topics 数组 双指针 排序 👍 4750 👎 0


package leetcode.editor.cn;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

/**
 * 三数之和
 * @author hongyubin
 * @date 2022-05-09 18:59:10
 */
public class P15_ThreeSum{
	 public static void main(String[] args) {
	 	 //测试代码
	 	 Solution solution = new P15_ThreeSum().new Solution();
	 }
	 
//力扣代码
//leetcode submit region begin(Prohibit modification and deletion)
class Solution {
	 	//双指针
    public List<List<Integer>> threeSum(int[] nums) {
		if(nums.length<2){
			return new ArrayList<>();
		}
		List<List<Integer>> result = new ArrayList<>();
    	//1.先进行排序
		Arrays.sort(nums);
		for (int i = 0; i < nums.length; i++) {
			//如果第i的值大于0则跳出，
			if(nums[i]>0){
				break;
			}
			//去重
			if(i>0&&nums[i] == nums[i-1]){
				continue;
			}
			//l,r 为左右指针，当l<r进入循环
			for (int l = i+1,r = nums.length-1;l<r;){
				//当三数只和=0加入,并且左右指针移动
				int sum = nums[i] + nums[l] + nums[r];
				if(sum == 0){
					List<Integer> threeSum = Arrays.asList(nums[i], nums[l], nums[r]);
					result.add(threeSum);
					//去重
					while (	l<r&& nums[l] == nums[l+1]) l++;
					while (	l<r&& nums[r] == nums[r-1]) r--;
					//指针下移
					l++;r--;
				}else if(sum<0){
					l++;
				}else{
					r--;
				}
			}
		}
		return result;
    }
}
//leetcode submit region end(Prohibit modification and deletion)

}
