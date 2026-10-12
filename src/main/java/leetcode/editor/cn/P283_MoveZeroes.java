//给定一个数组 nums，编写一个函数将所有 0 移动到数组的末尾，同时保持非零元素的相对顺序。
//
// 请注意 ，必须在不复制数组的情况下原地对数组进行操作。
//
//
//
// 示例 1:
//
//
//输入: nums = [0,1,0,3,12]
//输出: [1,3,12,0,0]
//
//
// 示例 2:
//
//
//输入: nums = [0]
//输出: [0]
//
//
//
// 提示:
//
//
//
// 1 <= nums.length <= 10⁴
// -2³¹ <= nums[i] <= 2³¹ - 1
//
//
//
//
// 进阶：你能尽量减少完成的操作次数吗？
// Related Topics 数组 双指针 👍 1572 👎 0


package leetcode.editor.cn;

/**
 * 移动零
 * @author hongyubin
 * @date 2022-05-05 22:02:00
 */
public class P283_MoveZeroes{
	 public static void main(String[] args) {
	 	 //测试代码
	 	 Solution solution = new P283_MoveZeroes().new Solution();
	 }

//力扣代码
//leetcode submit region begin(Prohibit modification and deletion)
class Solution {

	 	//移动零采用双指针解法，头指针指向非零元素
    public void moveZeroes(int[] nums) {
		int noZeroIndex = 0;
		for (int numIndex = 0; numIndex < nums.length; numIndex++) {
			//只有在i指针指向元素不为0情况noZeroIndex指针迁移
			if(nums[numIndex] != 0){
				nums[noZeroIndex] = nums[numIndex];
				if(numIndex != noZeroIndex){
					nums[numIndex]=0;
				}
				noZeroIndex++;
			}
		}

    }

	//解法二先将非零元素处理好，后面处理0
//	public void moveZeroes(int[] nums) {
//		int noZeroIndex = 0;
//		for (int numIndex = 0; numIndex < nums.length; numIndex++) {
//			//只有在i指针指向元素不为0情况noZeroIndex指针迁移
//			if(nums[numIndex] != 0){
//				nums[noZeroIndex] = nums[numIndex];
//				noZeroIndex++;
//			}
//		}
//		for (; noZeroIndex < nums.length; noZeroIndex++) {
//			nums[noZeroIndex] = 0;
//		}
//
//    }
}
//leetcode submit region end(Prohibit modification and deletion)

}
