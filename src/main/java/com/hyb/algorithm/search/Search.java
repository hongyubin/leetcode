package com.hyb.algorithm.search;

/**
 * @author hongyubin
 * @description:
 * @Copyright: 厦门神州鹰掌通家园项目组
 * @date 2023/7/24
 **/
public class Search {



	

	public static void main(String[] args) {
		int[] arr = new int[]{1,2,3,4,5,6,7,9,9,9,10};
//		int bsearch = bsearch(arr, 9);
		int bsearch = minBsearch(arr, 9);
		System.out.println(bsearch);
	}
	/**
	 * 二分查找
	 * @param arrays
	 * @param value
	 * @return
	 */
	public static int bsearch(int[] arrays,int value){
		int start = 0;
		int end = arrays.length-1;
		while (start<end){
			int mid = (start+end)>>1;
			if(arrays[mid]<value){
				start = mid+1;
			}else if(arrays[mid]>value){
				end = mid-1;
			}else {
				return mid;
			}

		}
		return -1;
	}

	/**
	 * 查找第一个等于某个数据的位置
	 */
	public static int minBsearch(int[] arrays,int value){
		if(arrays[0] == value){
			return 0;
		}
		int start = 0;
		int end = arrays.length-1;
		while (start<=end){
			int mid = (start+end)>>1;
			if(arrays[mid]>value){
				end = mid-1;
			}else if(arrays[mid]<value){
				start = mid+1;
			}else{
				if(arrays[mid-1]!=value ){
					return mid;
				}
				end = mid-1;
			}

		}
		return -1;
	}
}
