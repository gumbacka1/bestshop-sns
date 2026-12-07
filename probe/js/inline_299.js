
    window.dataLayer = window.dataLayer || [];
    function gtag() { dataLayer.push(arguments); }
    gtag('js', new Date());

    gtag('config', 'G-B7FEMREYKN');

/* ---- */


    function excel_export(searchfield, searchword) {

        if (confirm("데이터가 많을경우 다운로드 대기시간이 지연될 수 있습니다.\n다운로드 하시겠습니까?")) {
            location.href = './certi_excel_299.aspx?searchfield=' + searchfield + '&searchword=' + searchword;
        }

    }

    function SearchClick(grade) {

        $("#grade").val(grade);
        $("#searchform").submit();

    }

    function CERTI_POPUP(APP_NO, JOB_SCT, MACH_CODE) {
/*
        var popUrl = 'https://ef.kemco.or.kr/efficiency/ReportDesinerCall.do?appNo=' + APP_NO + '&jobSct=' + JOB_SCT + '&machCode=' + MACH_CODE;
        var popOption = "width=900, height=750, resizable=no, scrollbars=no, status=no;";    //팝업창 옵션(optoin)

        window.open(popUrl, "", popOption);
*/
    	  var popWidth     = "900";
		  var popHeight    = "800";
		  var screenWidth  = screen.availWidth;
		  var screenHeight = screen.availHeight;
		  var positionX    = (screenWidth-popWidth)/2;
		  var positionY    = (screenHeight-popHeight)/2;
		  var param       = "";
		  var codeReportSct = "";
		  
		  var key1 = APP_NO;
		  var key2 = JOB_SCT;
		  var key3 = MACH_CODE;
		  
		  if(key2 == "JOB001"){
		     if(key3 == "144"){
		        param += "&codeReportSct=EF02";
		     }else if(key3 == "151"){
		        param += "&codeReportSct=EF04";
		     }else if(key3 == "262"){
		        param += "&codeReportSct=EF05";
		     }else{
		        param += "&codeReportSct=EF01";
		     }
		  }else if(key2 == "JOB002"){
		     param += "&codeReportSct=EF07";
		  }
		  param += "&paramArr="+key1+":"+key2+":"+key3+":";
		  window.open("https://min24.energy.or.kr/report/data/ReportDesinerCall.do?sysCode=EFMS"+param,"","top="+positionY+", left="+positionX+", width="+popWidth+", height="+popHeight+", toolbar=no, menubar=no, scrollbars=yes, resizable=yes, copyhistory=no");

    }

    $(document).ready(function () {

        $(".post_paing_click").on("click", function () {

            var page = $(this).attr("id").replace("paging_", "");
            $("#page").val(page);
            $("#searchform").submit();

        });

        $("#record_cnt").change(function () {

            $("#searchform").submit();

        });

    });


/* ---- */


             var lang_kor = {
                 "decimal": "",
                 "emptyTable": "데이터가 없습니다.",
                 "info": "_START_ - _END_ (총 _TOTAL_ )",
                 "infoEmpty": "0",
                 "infoFiltered": "(전체 _MAX_  중 검색결과)",
                 "infoPostFix": "",
                 "thousands": ",",
                 "lengthMenu": "_MENU_ 개씩 보기",
                 "loadingRecords": "로딩중...",
                 "processing": "처리중...",
                 "search": "결과 내 검색 : ",
                 "zeroRecords": "검색된 데이터가 없습니다.",
                 "paginate": {
                     "first": "첫 페이지",
                     "last": "마지막 페이지",
                     "next": "다음",
                     "previous": "이전"
                 },
                 "aria": {
                     "sortAscending": " :  오름차순 정렬",
                     "sortDescending": " :  내림차순 정렬"
                 }
             };


             $(document).ready(function () {
                 $('#example').DataTable(
                     {
                         language: lang_kor,
                         ordering: false
                     }
                 );
             }
             );
  
/* ---- */

  (function(i,s,o,g,r,a,m){i['GoogleAnalyticsObject']=r;i[r]=i[r]||function(){
  (i[r].q=i[r].q||[]).push(arguments)},i[r].l=1*new Date();a=s.createElement(o),
  m=s.getElementsByTagName(o)[0];a.async=1;a.src=g;m.parentNode.insertBefore(a,m)
  })(window,document,'script','https://www.google-analytics.com/analytics.js','ga');
  ga('create', 'UA-92901113-1', 'auto');
  ga('send', 'pageview');
